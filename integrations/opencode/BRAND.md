# LoomCode brand

LoomCode is the Loom network harness. It is built on OpenCode (MIT); the
aesthetic is Loom's own.

## Palette

| Token | Hex | Use |
| --- | --- | --- |
| Violet | `#A78BFA` | primary accent, prompts, highlights |
| Deep violet | `#7C5CE6` | secondary accent, borders |
| Gold | `#F5C542` | active model, success, credits |
| Ink | `#0B0B12` | background |
| Mist | `#E8E6F0` | body text |

## Wordmark

The terminal splash uses the block wordmark:

```
  ╭──────────────────────────────────────────────╮
  │  L O O M C O D E                             │
  │  the loom network harness                    │
  │  built on OpenCode (MIT)                     │
  ╰──────────────────────────────────────────────╯
```

The vector mark lives at `brand/loomcode.svg`: three woven strands (two
violet, one gold) across a loom frame.

## Theme

The OpenCode TUI runs with the `shadesofpurple` built-in theme, set in
`~/.config/opencode/cli.json`:

```json
{ "theme": { "name": "shadesofpurple", "mode": "dark" } }
```

## Boundaries

OpenCode's compiled wordmark inside the TUI remains OpenCode's. LoomCode owns
the launcher, splash, agent, model names, palette, and docs; OpenCode keeps the
terminal UI and its MIT attribution.