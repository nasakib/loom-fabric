# Streamlined ClothOS + Loom + OpenCode

**Canonical stack:** one `loom-fabric` checkout + one `.venv` + local `Ollama` + **one agent client** + `ClothOS`/`Loom` on `:8087`.

## One-command unified mode

Canonical `clothos` command:

```powershell
.\.venv\Scripts\clothos.exe
```

`clothos` is now the minimal `ClothOS` CLI. No args starts `ClothOS + Loom + Ollama + OpenCode`. `clothos run "..."`, `clothos serve`, `clothos status`, `clothos recommend`, `clothos agent`, `clothos shell`, `clothos opencode`, `clothos unified`, `clothos start`, `clothos probe` are explicit. Legacy `clothos-agent`, `clothsh`, `clothos-opencode`, `clothos-unified` remain.

```powershell
.\ClothOS-Unified.bat
```

or:

```powershell
.\.venv\Scripts\clothos-unified.exe
```

This starts `ClothOS + Loom + Ollama` with `Start-ClothOS-System.ps1`, then opens `OpenCode` in `loom-fabric`, then exits `OpenCode`. It does not require `OpenClaw`, `Ray`, `clothos-agent`, `clothsh`, `Start-Fabric`, `Launch-Loom-Gateway`, or `loom start`. **`OpenCode` remains an external `opencode` executable; it is integrated through `ClothOS-Unified`, not rewritten into `ClothOS`.**

Bare args are `OpenCode` args; `clothos-unified run ...` is `opencode run ...`.

## Start the system

```powershell
cd C:\Users\natsa\Documents\loom-fabric

# Recommended for cross-environment Python hygiene; Start-ClothOS-System.ps1 also does this.
Remove-Item Env:PYTHONHOME -ErrorAction SilentlyContinue
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue

.\Start-ClothOS-System.ps1
```

This starts `Ollama` `:11434`, `ClothOS Unified Server` `loom.fabric.dashboard_server:app` `:8087`, and opens `http://127.0.0.1:8087/`.

Check:

```powershell
.\.venv\Scripts\loom.exe status
.\.venv\Scripts\loom.exe probe
.\.venv\Scripts\loom.exe recommend
```

## Choose ONE agent client

Do not run `OpenCode`, `OpenClaw`, `clothos-agent`, `clothsh`, `loom serve`, `Start-Fabric`, `Launch-Loom-Gateway`, and `loom start` together.

### Preferred `ClothOS`-like `OpenCode` agent

```powershell
.\ClothOS-OpenCode.bat
# or
.\.venv\Scripts\clothos-opencode.exe
```

Bare prompt:

```powershell
.\ClothOS-OpenCode.bat "fix this bug"
```

OpenCode-style run:

```powershell
.\ClothOS-OpenCode.bat run --model ollama/qwen2.5-coder:7b "fix this bug"
```

`ClothOS-OpenCode` starts `opencode` in `loom-fabric`, strips `PYTHONHOME` / `PYTHONPATH` / `VIRTUAL_ENV`, uses `opencode.jsonc`, and works with Windows `.ps1` / `.cmd` shims.

Default `opencode.jsonc` model:

```text
ollama/qwen2.5-coder:7b
```

OpenCode `/models`, `/reload`, `opencode run`, `opencode serve`, `opencode service`, `opencode mcp`, provider config, agent/command/skill config are **OpenCode** features; `clothos-opencode` delegates to `opencode`. `ClothOS` itself does not replace `OpenCode`; it is the `ClothOS` + `Loom` layer around it.

### Existing `ClothOS` agent CLI

```powershell
.\clothos-agent.bat
```

`clothos-agent` uses `loom.clothos.agent_cli` and local `Ollama`; it is not `OpenCode`. Use only if you do not want `OpenCode`.

### `ClothOS` shell

```powershell
.\.venv\Scripts\clothsh.exe
```

or:

```powershell
.\.venv\Scripts\clothos.exe
```

`clothsh` / `clothos` shell is not the `ClothOS` agent. Use only if you want `ClothOS` shell commands.

## Model

- Coding agent default in `opencode.jsonc`: `ollama/qwen2.5-coder:7b`.
- `ClothOS` `loom-coder` `ModelHead` uses `qwen2.5-coder:7b`.
- `ClothOS` loom model `loom-sovereign`: custom Ollama `FROM qwen2.5:32b` + system/parameters, not standalone newly trained weights.
- `loom-sovereign-70b` / `loom-70b` / `loom-70b-sovereign`: aliases to `llama3.3:70b` base weights + custom `Modelfile`, not proof of separate Loom-trained 70B weights.
- Unknown benchmark scores are `n/a`, not placeholder `70`.
- `loom recommend --live` measures `Ollama` speed only, not answer quality.

## Not required for single-PC streamlined mode

- **OpenClaw** `:18789` optional integration.
- **Ray two-PC** optional; single-PC mode does not need `Ray GCS` `:6379` / `Ray Dashboard` `:8265`.
- **OpenCode** optional if using `clothos-agent`.
- **clothsh** optional.
- **ClothOS `agent_cli`** optional if using `clothos-opencode`.

## Ports

- `ClothOS` / `Loom` `:8087`.
- `Ollama` `:11434`.
- `OpenCode` service is separate; use `opencode service status`, not port `:8087`.
- `OpenClaw` `:18789` optional.
- `Ray` `:6379` / `:8265` optional two-PC.
- `README` `:8002` is stale; use `:8087`.

## Docs

Use:

1. `ClothOS-Streamlined.md`
2. `C:\Users\natsa\Documents\CLOTHOS_SYSTEM_GUIDE.md`
3. `CLOTHOS_PLAIN_ENGLISH_GUIDE.md`
4. `README.md`
5. `.agent/FABRIC_DIRECTIVE.md`
6. `AGENTS.md`

`ClothOS_Documentation.md` is stale; it is replaced below with a pointer.

## Python / launchers

- `.venv`; `pyproject.toml`.
- `Start-ClothOS-System.ps1` is canonical.
- `Start-Fabric.bat`, `Launch-ClothOS-App.bat`, `Launch-ClothOS-Desktop.bat`, `Launch-Loom-Gateway.bat`, `loom serve`, `loom start`, `loom restart`, `loom stop`, `clothsh` are alternatives, not required.
- `clothos-agent.bat` / `clothos-agent` `ClothOS` agent.
- `ClothOS-OpenCode.bat` / `clothos-opencode` `OpenCode`.
