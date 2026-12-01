# Weft — Loom Fabric Harness

Weft is the ClothOS coding harness: a small, auditable agent that runs in the
terminal against local or hosted models. It is closer to a tool runner than to
an IDE — one loop, six tools, append-only transcripts — and it depends on
nothing beyond a model endpoint and the workspace.

The command is `weft`; `loomagent` remains as a legacy alias. The `loomcode`
command is a separate OpenCode-based integration (see `integrations/opencode`).

```powershell
weft -p "explain loom/harness/agent.py"
loomagent -p "..."       # legacy alias, same binary
```

## Quick start

```powershell
weft -p "add a test for loom/harness/tools.py and run it"
weft --permission read-only -p "explain how the allocator computes KV cache"
weft                      # interactive
clothos code -p "fix the failing test"
```

Local models come from Ollama on `http://127.0.0.1:11434` (tested with
`qwen2.5:7b` and `llama3.3:70b`); hosted models come from any configured
provider:

```powershell
weft --provider openrouter -p "explain loom/harness/agent.py"
weft --provider ryzen -p "summarize this module"
```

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
API-key assignments). `--resume <id>` reloads prior user/assistant turns, and
each transcript records the provider that produced it.

## Configuration

Defaults, then `~/.loom/harness.json`, then environment, then CLI flags:

| Env | Meaning |
| --- | --- |
| `LOOM_HARNESS_PROVIDER` | active provider name |
| `LOOM_HARNESS_MODEL` | default model |
| `LOOM_HARNESS_BASE_URL` | Ollama URL |
| `LOOM_HARNESS_OPENROUTER_BASE_URL` | OpenAI-compatible endpoint |
| `LOOM_HARNESS_API_KEY_FILE` | key file path |
| `LOOM_HARNESS_CONFIG` | profile file instead of `~/.loom/harness.json` |
| `LOOM_HARNESS_WORKSPACE` | default workspace |
| `LOOM_HARNESS_PERMISSION` | default permission |
| `LOOM_HARNESS_MAX_STEPS` | tool-loop limit |
| `LOOM_HARNESS_ALLOW_COMMANDS` | `false` disables shell |

## Architecture

```
loom/brand.py             product name, version, palette, credits
loom/harness/config.py    frozen settings, env/JSON precedence, provider registry
loom/harness/tools.py     workspace jail, six tools, JSON schemas
loom/harness/provider.py  Ollama and OpenAI-compatible clients
loom/harness/endpoint.py  transport-neutral endpoint for other components
loom/harness/session.py   JSONL transcripts and redaction
loom/harness/agent.py     system prompt -> tools -> final answer
loom/harness/cli.py       weft
loom/backend.py           shared backend resolution for Loom services
```

Add a provider by implementing `chat(messages, tools)` and returning an
assistant message dict; the loop is provider-agnostic.

## Providers

Providers are a named registry in `~/.loom/harness.json`; `provider` selects
the active entry:

```json
{
  "provider": "openrouter",
  "providers": {
    "ollama":     { "type": "ollama", "model": "qwen3-coder:30b" },
    "openrouter": { "type": "openai", "model": "qwen/qwen3-coder-30b-a3b-instruct" },
    "deepseek":   { "type": "openai", "base_url": "https://api.deepseek.com/v1",
                    "model": "deepseek-chat", "key_env": "DEEPSEEK_API_KEY" },
    "vllm":       { "type": "openai", "base_url": "http://192.168.99.20:8000/v1",
                    "model": "loom-4b" }
  }
}
```

- `type`: `ollama` (native `/api/chat`) or `openai` (any `/chat/completions`
  endpoint: OpenRouter, DeepSeek, Together, vLLM, llama.cpp server).
- Per provider: `model`, `base_url`, `key_env`, `key_file`, `referer`, `title`.
- Omitted key sources are inferred: `<NAME>_API_KEY` and `~/.loom/<name>.key`.
- `ollama` and `openrouter` exist even without a `providers` block.

```powershell
weft providers                 # name, type, model, health (one line each)
weft providers --no-check      # offline listing
weft --provider deepseek -p "trace this null deref"
weft set-key --provider deepseek

# register a backend without hand-editing JSON
weft add-provider deepseek --base-url https://api.deepseek.com/v1 `
    --model deepseek-chat --key-env DEEPSEEK_API_KEY --use
weft add-provider vllm --base-url http://192.168.99.20:8000/v1 `
    --model loom-4b --key-env VLLM_API_KEY
```

`LOOM_HARNESS_CONFIG` points the harness at a different profile file, which is
how you keep per-project provider sets. In the REPL or TUI, `/providers` lists
the registry and `/provider <name>` switches live, rebuilding the agent; a
failed switch reverts to the previous provider. `--model` overrides the
provider's default for that session only.

### Model discovery

```powershell
weft models                          # active provider
weft models --provider ryzen         # any registry entry
weft models --filter coder --limit 10
weft add-provider ryzen --type ollama --base-url http://100.74.98.21:11434
```

`add-provider` without `--model` lists the provider's live catalogue and asks
for a number or exact id. Non-interactive runs print the list and exit, telling
you to pass `--model`.

### Shared backend

`weft endpoint` prints the resolved backend so every Loom component uses the
same model:

```powershell
weft endpoint            # provider, model, chat URL
weft endpoint --json     # machine-readable
weft endpoint --env      # OPENAI_* lines for SDK-based services
weft endpoint --write    # publish ~/.loom/backend.json
```

Python code resolves it live:

```python
from loom.backend import load_backend, ollama_base_url

url = ollama_base_url()      # follows ~/.loom/harness.json
```

The live registry wins over the published snapshot, so switching provider or
pointing `LOOM_HARNESS_CONFIG` at a profile takes effect immediately.
`loom distill` and the ClothOS agent's cluster discovery already consult it.

Tool calling is model-specific. Verify with a read-only prompt before trusting a
peer model: local `qwen2.5:7b` emits native tool calls, while the peer node's
`qwen2.5-coder:7b` currently emits the call as JSON text, which the harness
treats as a final answer.

## OpenRouter

`OpenAICompatibleProvider` (OpenRouter is the built-in entry) is a plain
OpenAI-compatible client, so the same code drives OpenRouter, Together, vLLM,
or any `/chat/completions` server.

Key resolution order: explicit value, then `OPENROUTER_API_KEY`, then the key
file. Store the key once, with hidden input (no shell history, no transcript):

```powershell
weft set-key
```

That writes `~/.loom/openrouter.key` with user-only permissions. Equivalently,
set `OPENROUTER_API_KEY` for the session.

Model ids are namespaced (`qwen/qwen3-coder-30b-a3b-instruct`,
`anthropic/claude-sonnet-4.5`); `weft models` lists what the account can
reach. Health checks hit `/key`, which spends no tokens.

## Full-screen TUI

```powershell
weft --tui
```

Same agent, same tools, same permission model, rendered with Textual in the
Weft palette: scrolling transcript, status line (provider / model /
permission / workspace), prompt, and `/help`, `/tools`, `/session`, `/model`,
`/permission`, `/providers`, `/provider`, `/about`, `/clear`, `/exit`.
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
unsloth). The teacher endpoint defaults to the active Weft backend.

## Brand

All surface branding lives in `loom/brand.py`: product name, version, company,
owner, palette, and the credits table. Rename the product there and the CLI,
TUI, banner, `--version`, and `about` follow. The console script is declared in
`pyproject.toml` (`weft`, with `loomagent` kept as an alias).

Palette:

| Token | Hex | Use |
| --- | --- | --- |
| violet | `#7C5CFF` | wordmark, prompt, borders, active provider |
| lavender | `#B9A7FF` | secondary highlights |
| plum | `#2A1F45` | status bar background |
| ink | `#D9CFFF` | body text on plum |
| muted | `#6E6A86` | labels, rules |

Colour is disabled automatically when output is piped or `NO_COLOR` is set
(`WEFT_NO_COLOR=1` also works).

## Credits

Weft is original Python code. Its design lineage, and the work it stands on:

| Project | Contribution |
| --- | --- |
| Anthropic Claude Code | tool-loop, permission-mode, and transcript design lineage; studied via the [free-code](https://github.com/freecodexyz/free-code) source snapshot |
| Ollama | local inference runtime and the native tool-calling protocol |
| OpenAI-compatible APIs | OpenRouter, vLLM, Together, llama.cpp server interoperability |
| Qwen, DeepSeek, Meta | open-weight model families exercised against the harness |
| Textual, Rich, Typer | terminal UI, formatting, and CLI ergonomics |
| httpx | HTTP transport |
| Model Context Protocol | standard for external tool servers |

Branding and marks are proprietary; the source remains under the project
license.
