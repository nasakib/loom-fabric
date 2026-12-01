# free-code (local, unmodified)

`freecodexyz/free-code` is a reconstructed build of Claude Code from a leaked
source snapshot. It is **not** open source, has **no LICENSE file**, and the
upstream repository already removes Anthropic's prompt-level guardrails and
unlocks its experimental flags.

This integration keeps that checkout unmodified and only wires it to the local
Loom gateway. It does not rebrand, redistribute, or ship free-code as part of
ClothOS/Loom.

## Why there is no loomified copy here

- no license: rebranding or redistributing it would be copyright infringement
- deliberately guardrail-free autonomous shell agent: not something to embed in
  a product

Use it locally, at your own risk, against your own local models.

## Build (upstream)

Requires Bun >= 1.3.11:

```powershell
git clone https://github.com/freecodexyz/free-code.git C:\Users\natsa\Documents\free-code
cd C:\Users\natsa\Documents\free-code
bun install
bun run build:dev:full      # all working experimental flags
```

## Point it at Loom

The Loom gateway exposes both OpenAI-compatible (`/v1/chat/completions`) and
Anthropic-compatible (`/v1/messages`) endpoints on port 8002.

```powershell
$env:ANTHROPIC_BASE_URL = "http://127.0.0.1:8002"
$env:ANTHROPIC_API_KEY = (Get-Content C:\Users\natsa\Documents\loom-fabric\.loom_master_token -Raw).Trim()
$env:ANTHROPIC_AUTH_TOKEN = $env:ANTHROPIC_API_KEY
.\cli-dev
```

The gateway does not validate the key today; any non-empty value works, but
using the fabric token keeps the habit correct for when it does.

## Helper

```powershell
.\integrations\free-code\run-local.ps1 -FreeCodePath C:\Users\natsa\Documents\free-code
.\integrations\free-code\run-local.ps1 -FreeCodePath C:\Users\natsa\Documents\free-code -Prompt "say OK"
```

The helper starts the Loom gateway if needed, sets the environment, and runs
`cli-dev`, `cli`, or `bun run src/entrypoints/cli.tsx` in that order.