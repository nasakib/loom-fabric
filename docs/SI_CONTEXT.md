# SI context

SI context is the small, durable memory that keeps the workspace continuous as
you move between chapters, tabs, and reloads. It is not a model; it is a
workspace-scoped record of where you were.

## What is stored

- active tab and chapter
- current task text
- the last 40 chat messages (sender, text, time, channel, colours)
- workspace path and update timestamp

Stored per workspace in the existing SQLite WAL state store under
`si_context:<workspace-hash>`. No telemetry, no cross-workspace sharing.

## API

```
GET    /api/si/context      read the context for the repository workspace
POST   /api/si/context      save {active_tab, active_chapter, task, chat}
DELETE /api/si/context      clear the context
```

Strings are trimmed server-side (task 2,000 chars, message 4,000, chat 40).

## Frontend behaviour

- tab switches, chapter changes, task edits, and chat turns schedule a save
  (700 ms debounce); `beforeunload` sends a beacon so the last state survives
  a close.
- on load, the dashboard restores the task, chat history, and active tab, then
  shows "SI context restored".
- chat messages are rendered with escaped text and validated colours; a stored
  transcript cannot inject HTML or CSS.
- chat requests include the last 8 exchanges as conversation context, so the
  model sees the thread rather than only the newest line.

## CLI

```powershell
weft context           # show task, tab, chat count, updated
weft context --json
weft context --clear   # forget this workspace's context
```

Run it from the workspace root; the key is derived from the absolute path.

## Healthy boundaries

- local only; delete with `weft context --clear` or the API
- bounded: no unbounded transcript growth
- explicit: the UI shows when context was restored
- no hidden inference: the model sees the same transcript you do