"""Deploy + start ggml-rpc-server on the Ryzen 7 head node via a Ray detached actor.

Makes the head's idle RAM available to the local CUDA llama-server as a remote
spill target (--rpc), so the 32B/70B stop thrashing skyTech's 40 GB of RAM.

The previous attempt used a Ray *job* with DETACHED_PROCESS flags; Ray reaped
the spawned child anyway. This version uses a Ray *actor* (with lifetime=
"detached") which is the canonical pattern for persistent daemons.

Usage::

    .venv\\Scripts\\python.exe scripts\\deploy_rpc_to_head.py [--port 50052]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

DASHBOARD_URL = "http://100.74.98.21:8265"
NEEDED = ["ggml-rpc-server.exe", "ggml-rpc.dll", "ggml.dll", "libomp.dll"]
NEEDED += [
    f"ggml-cpu-{x}.dll"
    for x in (
        "x64", "zen4", "haswell", "skylakex", "icelake", "cannonlake",
        "alderlake", "cascadelake", "cooperlake", "sapphirerapids", "sse42",
        "ivybridge", "sandybridge", "piledriver",
    )
]

ACTOR_PY = '''\
import os
import pathlib
import subprocess
import sys
import time

import ray


@ray.remote
class RpcServer:
    """Detached Ray actor that owns a single ggml-rpc-server subprocess.

    lifetime="detached" survives the launching script exiting, so the
    rpc-server keeps running until explicitly killed via ray.kill().
    """

    def __init__(self, exe_name: str, port: int, host: str, threads: int):
        self.port = port
        self.proc = subprocess.Popen(
            [exe_name, "--host", host, "--port", str(port), "--threads", str(threads)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
        print(f"[RpcServer] pid={self.proc.pid} listening on {host}:{port}", flush=True)

    def alive(self) -> dict:
        rc = self.proc.poll()
        return {"pid": self.proc.pid, "running": rc is None, "port": self.port}

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 50052
    host = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    exe_name = "ggml-rpc-server.exe"
    RpcServer.options(name="loom_rpc_server", lifetime="detached", max_restarts=-1).remote(
        exe_name, port, host, threads,
    )
    # Keep the driver alive briefly so Ray has time to register the actor
    time.sleep(60)
'''


def _stage_payload(payload_dir: Path, src: Path) -> Path:
    payload_dir.mkdir(parents=True, exist_ok=True)
    for name in NEEDED:
        f = src / name
        if f.exists():
            shutil.copy2(f, payload_dir / name)
    (payload_dir / "rpc_actor.py").write_text(ACTOR_PY, encoding="utf-8")
    return payload_dir


def _wait_for_port(host: str, port: int, timeout_s: int = 30) -> bool:
    """Poll until host:port accepts a TCP connection or timeout."""
    import socket
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1.5)
            try:
                s.connect((host, port))
                return True
            except OSError:
                time.sleep(1.0)
    return False


def _ensure_actor_alive(dashboard_url: str, port: int) -> bool:
    """Best-effort check that the named detached actor still exists."""
    try:
        import ray
        ray.init(dashboard_url=dashboard_url, ignore_reinit_error=True)
        actor = ray.get_actor("loom_rpc_server")
        info = ray.get(actor.alive.remote())
        print(f"[host] existing actor pid={info['pid']} running={info['running']}")
        return bool(info["running"])
    except Exception as e:  # noqa: BLE001
        print(f"[host] no live actor: {e}")
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=50052)
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--dashboard", default=DASHBOARD_URL)
    ap.add_argument("--local-bind", default="192.168.99.1",
                    help="Host IP this machine advertises as the rpc target (added to firewall rule).")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    src = root / "loom" / "clothos_root" / "bin" / "cuda"
    payload_dir = root / "scripts" / "_rpc_payload"
    _stage_payload(payload_dir, src)
    print(f"staged {len(list(payload_dir.glob('*')))} files in {payload_dir}")

    from ray.job_submission import JobSubmissionClient
    client = JobSubmissionClient(args.dashboard)

    # Quick check: is the actor already alive from a prior launch?
    try:
        import ray as _ray
        _ray.init(dashboard_url=args.dashboard, ignore_reinit_error=True)
        try:
            existing = _ray.get_actor("loom_rpc_server")
            info = _ray.get(existing.alive.remote())
            if info["running"]:
                print(f"rpc-server already running on head (pid={info['pid']} port={info['port']})")
                return 0
        except Exception:
            pass
    except Exception:
        pass

    job_id = client.submit_job(
        entrypoint=f"python rpc_actor.py {args.port} {args.host} {args.threads}",
        runtime_env={"working_dir": str(payload_dir)},
    )
    print(f"submitted job {job_id}")

    # Wait for port to come up (head is 100.74.98.21 on Tailscale)
    target = "100.74.98.21" if "100.74" in args.dashboard else "127.0.0.1"
    if _wait_for_port(target, args.port, timeout_s=60):
        print(f"rpc-server listening on {target}:{args.port}")
    else:
        logs = client.get_job_logs(job_id)
        print(f"job did not open port; last logs:\n{''.join(logs[-30:])}")
        return 1

    # Add firewall rule on this side so we can reach 50052 outbound (and head inbound)
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"New-NetFirewallRule -DisplayName 'Loom RPC {args.port}' "
             f"-Direction Inbound -LocalPort {args.port} -Protocol TCP -Action Allow -Profile Any -ErrorAction SilentlyContinue"],
            timeout=15, check=False,
        )
    except Exception as e:  # noqa: BLE001
        print(f"firewall rule best-effort: {e}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
