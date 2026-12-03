# Cross-platform plan: Linux and macOS

Goal: the fabric core — gateway, dashboard, weft, CLI, telemetry — runs headless
on Linux and macOS from the same wheel, starts as a service, and exposes metrics
any monitor can read. Windows-only subsystems stay behind extras.

Written 2026-12-03, after the path and cluster-address refactor.

## 1. What runs where today

| Component | Windows | Linux | macOS | Notes |
| --- | --- | --- | --- | --- |
| `loom.gateway` (FastAPI) | yes | expected | expected | no OS calls in the request path |
| `loom.fabric.dashboard_server` | yes | expected | expected | binds loopback, token guarded |
| `loom.harness` (weft) | yes | expected | expected | shell tools need review |
| `loom.cli` (`loom`) | yes | partial | partial | launcher paths are Windows-shaped |
| `loom.stitch` profiler | yes | partial | no | NVML works; AMD path is OpenCL/DLL |
| `loom.clothos.kernel` | yes | no | no | PowerShell, `winreg`, `schtasks`, WMI |
| `wcos` personas | yes | no | no | Windows path semantics by design |
| RX 580 OpenCL kernels | yes | no | no | `OpenCL.dll`, vendor-specific |
| FreeCAD / audio / TTS | yes | no | no | external binaries |
| React Native app | yes | yes | yes | JS, server-side only |

## 2. Known blockers

- `powershell` invoked in 30 files, `taskkill` in 11, `CREATE_NO_WINDOW` in 10,
  `ctypes.windll` in 7, `winreg` and `schtasks` once each.
- Launchers: batch files dominate; `scripts/unix/` holds three shell scripts.
- 75 files still contain literal cluster addresses. Harmless for portability (the
  loader handles the default) but they make a second cluster confusing.
- No service integration: no systemd unit, no launchd plist, no supervisor.
- No metrics endpoint; telemetry is dashboard-only.
- `ray[default]` is a hard dependency and heavy on macOS.

## 3. Phases

### P0 — compatibility layer and core call sites

1. Add `loom/platform_compat.py`: `kill_tree` (psutil), `open_url`,
   `no_window_kwargs`, `run_shell` (raises a named error off its supported OS),
   `service_kind`.
2. Replace Windows-only calls in `loom/gateway`, `loom/fabric/dashboard_server.py`,
   `loom/harness`, `loom/cli`. Leave `loom/clothos` for P5.
3. Guard optional imports (`pyttsx3`, `fitz`, `docx`, `pptx`, `soundfile`) behind
   their extras with an actionable message.
4. Add `macos-latest` to the CI matrix; keep the hermetic subset.

Done when the gate and the hermetic tests pass on Ubuntu, Windows and macOS, and
`loom serve` answers `/health` on Linux without any Windows API call.

### P1 — service integration and supervisor

1. `loom up`: start gateway, dashboard and any configured workers under one
   supervisor with ordered startup and clean shutdown.
2. `packaging/systemd/loom.service` with `Restart=on-failure` and a dedicated
   slice; `packaging/launchd/holdings.vectorcore.loom.plist` with `KeepAlive`.
3. `loom service install|status|uninstall` selecting the right backend.

Done when `systemctl --user start loom` and `launchctl load` both bring the fabric
up and it survives one forced kill.

### P2 — metrics

1. `/metrics` in OpenMetrics format on the gateway: requests, latency, tokens/sec,
   queue depth, node status, model load.
2. Linux: run under the `loom.slice` cgroup so `systemd-cgtop` shows it as a row.
3. Document the six lines a monitor needs to scrape it.

Done when a fresh Grafana/netdata instance shows fabric panels from the endpoint.

### P3 — GPU backends

1. NVML everywhere (already cross-platform).
2. Linux AMD via `rocm-smi` JSON; report "unsupported" where absent.
3. macOS: report Metal as unsupported rather than guessing; revisit only if a
   real Apple target exists.

### P4 — desktop panels

| OS | Closest native placement | How |
| --- | --- | --- |
| Windows | none (Task Manager is closed) | own Task-Manager-styled window, grouped process, perf counters |
| Linux | KDE Plasma System Monitor | custom command sensor + page, shipped as an optional package |
| macOS | none (Activity Monitor is closed) | menu-bar app or the web HUD |

GNOME System Monitor, `htop`, `btop` and Activity Monitor have no third-party
section API. Do not plan around them.

### P5 — Windows-only subsystems

Move `clothos/kernel`, personas, FreeCAD, audio/TTS and the RX 580 kernels behind
the `labs` extra. They keep working on Windows and are simply absent elsewhere,
with a clear message rather than an ImportError.

## 4. Non-goals

- A cross-vendor tensor split. Still not supported; the README says so.
- Apple Silicon GPU inference in this cycle.
- Emulating the ClothOS kernel shell on POSIX.
- Rewriting the two 12k-line monoliths as part of the port.

## 5. Verification

```powershell
# per OS, from a clean clone
uv pip install -e ".[dev]"
.venv\Scripts\python.exe tools\smoke_test.py     # windows
.venv/bin/python tools/smoke_test.py             # linux, macos
python -m pytest tests -q -m "not hardware and not integration"
loom serve --port 8087        # /health returns 200
```

CI must run the first two lines on all three operating systems before P0 closes.
