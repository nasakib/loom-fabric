# LoomCode (OpenCode + Loom)

LoomCode is the Loom network harness: OpenCode (MIT) configured with a `loom`
provider, a `loom` primary agent, and gateway auto-start. Credit for the agent
belongs to OpenCode (Copyright (c) 2025 opencode, MIT); see `LICENSE` and
`NOTICE.md`.

The `loom` provider points at the local Loom gateway
(`http://127.0.0.1:8002/v1`), which exposes an OpenAI-compatible API over
Ollama.

## Install

```powershell
.\integrations\opencode\install.ps1
```

It merges the provider into `~/.config/opencode/opencode.json` (creating a
timestamped backup) without touching your MCP servers.

## Run

```powershell
loomcode
# or
loomcode run -m loom/loom-sovereign-fast:latest "add a test for the allocator"
```

The wrapper starts the Loom gateway if it is not already listening, then runs
`opencode`. Use `/models` inside OpenCode to switch between:

- `loom/loom-sovereign-fast:latest` (default, 7B)
- `loom/loom-sovereign:latest` (32B)
- `loom/loom-sovereign-70b:latest` (70B)
- `loom/qwen2.5-coder:7b`

## Manual start

```powershell
& .venv\Scripts\python.exe -m uvicorn loom.gateway.app:app --host 127.0.0.1 --port 8002
```

Then point any OpenAI-compatible client at `http://127.0.0.1:8002/v1`.

## Look

LoomCode shares the Weft purple palette (violet, lavender, plum) and the
family splash lockup; see `BRAND.md` and `brand/loomcode.svg`. The TUI runs
the `shadesofpurple` theme.

## Notes

- OpenCode configuration schema: https://opencode.ai/config.json
- The provider uses the deprecated singular `provider` key because custom
  `baseURL`/`apiKey` overrides still live there in OpenCode 2.4.x.
- The gateway forwards tool definitions and returns `tool_calls`, so OpenCode
  can edit files and run commands.