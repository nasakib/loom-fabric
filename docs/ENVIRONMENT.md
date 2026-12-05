# Environment awareness

Weft can describe the machine it is running on without sending anything
offline. The goal is calibration, not surveillance: every probe is read-only,
time-bounded, and local.

## What is probed

| Signal | Source | Timeout |
| --- | --- | --- |
| GPU name, VRAM, load, temperature | `nvidia-smi` | 3 s |
| CPU count, RAM | `psutil` | in-process |
| Git root, branch, dirty state | `git` in the workspace | 3 s |
| Ollama models and loaded models | `127.0.0.1:11434` | 0.8 s |
| Loom gateway | `127.0.0.1:8002/health` | 0.8 s |
| Peer node | TCP `192.168.99.2:11434` | 0.35 s |
| Training job | process cmdline contains `train_lora.py` | in-process |

## Where it shows up

```powershell
weft env            # human-readable snapshot
weft env --json     # machine-readable
```

Inside Weft: `/env`. Inside the agent loop: the `loom_env` tool.

What it does with the data:

- suggests a model that fits free VRAM and notes when you are already loaded;
- warns when VRAM is tight, Ollama is down, a training job is running, or the
  working tree is dirty;
- never chooses for you: the model/provider stays explicit.

## Healthy boundaries

- No telemetry, no network calls beyond the local endpoints above.
- No file content is read; git only reports root/branch/dirty.
- Every probe fails soft: offline or missing tools produce notes, not errors.
- Nothing is written; the snapshot is ephemeral.
- Mutating dashboard routes (`/api/agent/directive`, `/api/cluster/action`, `/api/files/analyze`) require loopback or `X-Fabric-Token` / `Authorization: Bearer <token>` (see `SECURITY.md`).

## Next signals worth adding

- project profile discovery: test command, package manager, `AGENTS.md`;
- peer model catalogue with tool-calling capability, used only as a fallback;
- thermal/power guard that pauses heavy generation when the GPU is hot;
- time-of-day preferences (interactive by day, batch/training at night);
- opt-in local preference memory, stored in `~/.loom` and editable/deletable.