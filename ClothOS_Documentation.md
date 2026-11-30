# ClothOS Documentation

`ClothOS` is part of `loom-fabric`. Do not treat this file as a separate `ClothOS` product.

**Canonical streamlined setup:** see `ClothOS-Streamlined.md`.

Current references:

- `C:\Users\natsa\Documents\CLOTHOS_SYSTEM_GUIDE.md`
- `CLOTHOS_PLAIN_ENGLISH_GUIDE.md`
- `README.md`
- `.agent/FABRIC_DIRECTIVE.md`
- `AGENTS.md`

Canonical service:

```powershell
.\Start-ClothOS-System.ps1
```

`ClothOS` / `Loom` `:8087`; `Ollama` `:11434`; one agent client.

`OpenCode` bridge:

```powershell
.\ClothOS-OpenCode.bat
```

`ClothOS` `clothos-agent` and `clothos` / `clothsh` remain available, but choose one.

`ClothOS` `clothos-agent` uses `loom.clothos.agent_cli`.
`clothos-opencode` delegates to `OpenCode`.
`clothos` / `clothsh` is `loom.clothos.shell`.
