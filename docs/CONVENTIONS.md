# Engineering conventions

These rules exist so ClothOS stays approachable. When a rule and an existing
file disagree, fix the file or document the exception in the PR.

## Layout

| Path | Owns |
| --- | --- |
| `loom/harness/` | Coding-agent loop, tools, providers, sessions, CLI |
| `loom/gen/` | Text/image/video/code generation entry points |
| `loom/training/` | Dataset generation and training bridges |
| `loom/clothos/` | Runtime, kernel shims, art/CAD, agent CLI |
| `loom/fabric/` | Dashboard, telemetry, worker, state store |
| `loom/stitch/` | Hardware profiling and allocation math |
| `tools/` | Operator scripts; no business logic |
| `tests/` | Hermetic pytest suite; hardware tests are marked |

Do not add a new top-level package for a feature that belongs in an existing
one. New packages need a docstring, tests, and a README/Docs entry.

## Python

- Target Python 3.10+. Use `from __future__ import annotations`.
- Type hints on public functions; return concrete types, not `Any`.
- Prefer dataclasses or pydantic models over dicts for structured data.
- Never hardcode user-specific absolute paths. Derive from `Path(__file__)`,
  config, or CLI flags.
- Keep modules under roughly 600 lines; split by responsibility.

## Errors and logging

- Raise specific exceptions (`ToolError`, `ProviderError`, `AgentError`).
- Libraries never call `sys.exit`; the CLI translates exceptions to exit codes.
- No bare `except:`. Catch the narrow exception and either recover or re-raise.
- Use `logging.getLogger(__name__)`; libraries never `print`.

## Security

- Secrets come from the environment; never commit tokens.
- Session transcripts pass through `loom.harness.session.redact`.
- Harness file tools are workspace-jailed by default; `danger-full-access` is
  explicit and still refuses `.env`, SSH keys, and cloud credential files.
- Command execution never uses `shell=True`; destructive machine-scope commands
  are blocklisted.
- The dashboard's host-shell endpoint (`/api/os/shell/exec`) and host VFS writes
  (`/api/os/vfs/write` under `/mnt/`) require the shared fabric token
  (`X-Fabric-Token`) and a cluster-node source IP. They fail closed when no token
  is configured. Do not widen either check to a subnet.
- Servers bind `127.0.0.1` unless the operator opts into a LAN bind.

## Tests

- Unit tests must run without GPU, network, or Ollama: inject fakes
  (`chat_fn`, `FakeProvider`).
- Mark device/network tests with `@pytest.mark.hardware` or `@pytest.mark.integration`.
- Every bug fix gets a regression test in the same change.

```powershell
python -m pytest tests/test_harness_tools.py tests/test_harness_agent.py tests/test_gen_and_distill.py -q
ruff check loom/harness loom/gen loom/training
```

## Deprecations

- A moved module keeps a shim at the old path for one minor release, emitting
  `DeprecationWarning`.
- Remove shims on the next minor release; do not extend them silently.

## Documentation

- The first docstring line states what the module does, not what it aspires to be.
- Document behavior you rely on: permissions, formats, exit codes.
- If a feature is simulated, say so in the docstring and the README.
- Update `README.md` and the relevant `docs/` page in the same change.

## Commits

- `type(scope): imperative summary` (for example `feat(harness): add workspace jail`).
- One logical change per commit; tests included.
- Describe verification in the body (commands run, results).