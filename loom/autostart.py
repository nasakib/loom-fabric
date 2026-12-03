"""Auto-start contract: a client ensures the fabric is up before it works.

There is no separate "start the network" step. Any entry point calls
``ensure_fabric()``; it reuses a healthy server, otherwise starts one detached
and records where it is in ``$LOOM_HOME/fabric.json``.

The user never has to know a port. If the recorded port is taken by something
else, the next free one is chosen.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

from loom.paths import state_path

HOST = "127.0.0.1"
DEFAULT_PORT = 8087
PORT_SCAN_LIMIT = 20
PROBE_TIMEOUT = 0.3
START_TIMEOUT = 90.0
POLL_INTERVAL = 0.2
STATE_NAME = "fabric.json"
LOG_NAME = "fabric.log"
SERVER_TARGET = "loom.fabric.dashboard_server:app"


class FabricStartError(RuntimeError):
    """Raised when the fabric could not be started; carries the log path."""

    def __init__(self, message: str, log_path: Path):
        super().__init__(message)
        self.log_path = log_path


def state_file() -> Path:
    return state_path(STATE_NAME)


def log_file() -> Path:
    logs = state_path("logs")
    logs.mkdir(parents=True, exist_ok=True)
    return logs / LOG_NAME


def read_state() -> Dict[str, Any]:
    try:
        return json.loads(state_file().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def write_state(state: Dict[str, Any]) -> None:
    state_file().parent.mkdir(parents=True, exist_ok=True)
    state_file().write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")


def clear_state() -> None:
    try:
        state_file().unlink()
    except OSError:
        pass


def port_open(port: int, host: str = HOST) -> bool:
    try:
        with socket.create_connection((host, port), timeout=PROBE_TIMEOUT):
            return True
    except OSError:
        return False


def healthy(port: int, host: str = HOST) -> bool:
    url = f"http://{host}:{port}/health"
    try:
        with urllib.request.urlopen(url, timeout=PROBE_TIMEOUT) as response:
            return 200 <= response.status < 400
    except (urllib.error.URLError, OSError, ValueError):
        return False


def fabric_url(state: Optional[Dict[str, Any]] = None) -> str:
    current = state if state is not None else read_state()
    return f"http://{HOST}:{int(current.get('port') or DEFAULT_PORT)}"


def is_running(state: Optional[Dict[str, Any]] = None) -> bool:
    current = state if state is not None else read_state()
    port = int(current.get("port") or 0)
    return bool(port) and healthy(port)


def _pid_alive(pid: int) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    return True


def pick_port(start: int = DEFAULT_PORT, host: str = HOST) -> int:
    """First free port at or after ``start``; ``start`` when the range is full."""
    for port in range(start, start + PORT_SCAN_LIMIT):
        if not port_open(port, host):
            return port
    return start


def _spawn(port: int) -> subprocess.Popen:
    log = log_file()
    handle = open(log, "ab")
    kwargs: Dict[str, Any] = {
        "stdout": handle,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
        "cwd": str(Path.cwd()),
    }
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    else:
        kwargs["start_new_session"] = True
    command = [
        sys.executable,
        "-m",
        "uvicorn",
        SERVER_TARGET,
        "--host",
        HOST,
        "--port",
        str(port),
        "--log-level",
        "warning",
    ]
    try:
        return subprocess.Popen(command, **kwargs)
    finally:
        handle.close()


def _wait_for_health(port: int, timeout: float, process: Optional[subprocess.Popen] = None) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if healthy(port):
            return True
        if process is not None and process.poll() is not None:
            return False
        time.sleep(POLL_INTERVAL)
    return False


def ensure_fabric(
    timeout: float = START_TIMEOUT,
    quiet: bool = True,
    port: Optional[int] = None,
) -> Dict[str, Any]:
    """Returns a state dict describing a healthy fabric, starting one if needed."""
    state = read_state()
    if is_running(state):
        return state

    recorded = int(state.get("port") or 0)
    if recorded and _pid_alive(int(state.get("pid") or 0)):
        # A server is already coming up; give it the original timeout.
        if _wait_for_health(recorded, timeout):
            return {**state, "port": recorded}

    chosen = port or pick_port(recorded or DEFAULT_PORT)
    try:
        process = _spawn(chosen)
    except OSError as exc:
        raise FabricStartError(f"could not start the fabric: {exc}", log_file()) from exc

    if not _wait_for_health(chosen, timeout, process):
        try:
            process.terminate()
        except OSError:
            pass
        raise FabricStartError(
            f"fabric did not become healthy on port {chosen}", log_file()
        )

    state = {
        "port": chosen,
        "pid": process.pid,
        "started_at": time.time(),
        "version": _version(),
        "log": str(log_file()),
    }
    write_state(state)
    if not quiet:
        print(f"Fabric started on :{chosen}")
    return state


def stop_fabric() -> bool:
    """Stops the recorded server process. Returns True when something was stopped."""
    state = read_state()
    pid = int(state.get("pid") or 0)
    stopped = False
    if pid and _pid_alive(pid):
        try:
            import psutil

            process = psutil.Process(pid)
            for child in process.children(recursive=True):
                child.terminate()
            process.terminate()
            stopped = True
        except Exception:
            try:
                os.kill(pid, 15)
                stopped = True
            except OSError:
                pass
    clear_state()
    return stopped


def _version() -> str:
    try:
        from loom import __version__

        return str(__version__)
    except Exception:
        return "unknown"
