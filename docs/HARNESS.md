# Loom harness (`loomcode`)

A small, auditable coding agent for this machine. It is closer to a tool
runner than to an IDE: one loop, six tools, local models, append-only
transcripts. It is ClothOS-native in the same way opencode is terminal-native,
but it only depends on Ollama and the workspace.

## Quick start

```powershell
loomcode -p "add a test for loom/harness/tools.py and run it"
loomcode --permission read-only -p "explain how the allocator computes KV cache"
loomcode                      # interactive
clothos code -p "fix the failing test"
```

Requires Ollama on `http://127.0.0.1:11434` and a tool-capable model (tested
with `qwen2.5:7b` and `llama3.3:70b`).

## Permissions

| Mode | Read | Write | Commands |
| --- | --- | --- | --- |
| `read-only` | workspace | no | no |
| `workspace-write` (default) | workspace | workspace | yes, blocklist |
| `danger-full-access` | anywhere except secrets | anywhere except secrets | yes, blocklist |

Sensitive names (`.env`, `id_rsa`, `.ssh/`, `.aws/`, `.kube/`) are denied in
every mode.

## Tools

| Tool | Purpose |
| --- | --- |
| `read_file` | Numbered text read, byte and line limited |
| `write_file` | Atomic create/replace |
| `edit_file` | Exact-string patch, unique match enforced |
| `list_dir` | Directory listing, skips .git, node_modules, .venv |
| `grep` | Regex search with optional glob |
| `run_command` | PowerShell (Windows) or bash, timeout, scrubbed env |

There is no browser or network tool. Add one deliberately, with tests.

## Sessions

Transcripts are JSONL under `~/.loom/sessions/`. Every record passes through a
redactor for common token shapes (`sk-...`, `ghp_...`, bearer headers,
API-key assignments). `--resume <id>` reloads prior user/assistant turns.

## Configuration

Defaults, then `~/.loom/harness.json`, then environment, then CLI flags:

| Env | Meaning |
| --- | --- |
| `LOOM_HARNESS_MODEL` | default model |
| `LOOM_HARNESS_BASE_URL` | Ollama URL |
| `LOOM_HARNESS_WORKSPACE` | default workspace |
| `LOOM_HARNESS_PERMISSION` | default permission |
| `LOOM_HARNESS_MAX_STEPS` | tool-loop limit |
| `LOOM_HARNESS_ALLOW_COMMANDS` | `false` disables shell |

## Architecture

```
loom/harness/config.py    frozen settings, env/JSON precedence
loom/harness/tools.py     workspace jail, six tools, JSON schemas
loom/harness/provider.py  Ollama /api/chat client with tool calls
loom/harness/session.py   JSONL transcripts and redaction
loom/harness/agent.py     system prompt -> tools -> final answer
loom/harness/cli.py       loomcode
```

Add a provider by implementing `chat(messages, tools)` and returning an
assistant message dict; the loop is provider-agnostic.


## Full-screen TUI

```powershell
loomagent --tui
```

(`loomcode` is the OpenCode-based LoomCode harness; `loomagent` is this
Python harness.)

Same agent, same tools, same permission model, rendered with Textual:
scrolling transcript, status line (model / permission / workspace), prompt,
and `/help`, `/tools`, `/session`, `/model`, `/permission`, `/clear`, `/exit`.
Install the extra with `pip install -e .[tui]`.

## Generation

```powershell
loom gen text "explain zero-copy IO" --model qwen2.5:7b
loom gen image "purple loom over stars" -o generated/loom.png
loom gen video "orbiting rings" --seconds 3 --fps 12
loom gen code "create a FastAPI health endpoint" -w generated_service
```

Text is a real model call. Images and GIFs are procedural and deterministic
(same prompt, same bytes); no diffusion backend is installed, and the docs say
so.

## Distillation

```powershell
loom distill --teacher llama3.3:70b --student loom-sovereign-fast:latest --count 32
```

Writes deduplicated JSONL plus a `.manifest.json`. This produces a dataset;
weights are not modified. Fine-tuning stays external (llama.cpp, axolotl,
unsloth).