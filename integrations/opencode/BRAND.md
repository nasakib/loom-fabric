# LoomCode brand

LoomCode is the Loom network harness built on OpenCode (MIT). It shares the
Weft palette so the two surfaces read as one product family; Weft is the
native Python harness (`loom/harness`), LoomCode is the OpenCode integration.

## Palette

Colors mirror `loom/brand.py`, the single source of truth for the family:

| Token | Hex | Use |
| --- | --- | --- |
| Violet | `#7C5CFF` | primary accent, wordmark, prompts |
| Lavender | `#B9A7FF` | secondary accent, active model, highlights |
| Plum | `#2A1F45` | panels, status bar |
| Ink | `#0B0B12` | background |
| Mist | `#E8E6F0` | body text |

## Wordmark

The terminal splash uses the family lockup:

```
  ▌ L O O M C O D E
  ▌ OpenCode integration · Loom Fabric
  ▌ built on OpenCode (MIT)
```

The PowerShell splash falls back to `|` where the console cannot encode `▌`.

The vector mark lives at `brand/loomcode.svg`: three woven strands in
violet, lavender, and plum across a loom frame.

## Theme

The OpenCode TUI runs with the `shadesofpurple` built-in theme, set in
`~/.config/opencode/cli.json`:

```json
{ "theme": { "name": "shadesofpurple", "mode": "dark" } }
```

## Boundaries

OpenCode's compiled wordmark inside the TUI remains OpenCode's. LoomCode owns
the launcher, splash, agent, model names, palette, and docs; OpenCode keeps the
terminal UI and its MIT attribution. The native Weft harness keeps its own
purple lockup and credits Anthropic's Claude Code design lineage.
