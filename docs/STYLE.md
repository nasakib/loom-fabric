# Style & Conventions — `loom-fabric`

> Single-page style reference. Apply it consistently and code reviewers only need to point here.

---

## 1. Module docstring shape (the dominant convention in this repo)

Every Python module opens with a **three-part** docstring:

```python
"""<Module name> (`<qualified.path>`).

<One-sentence summary of the module's responsibility in the larger system.>

<Optional longer paragraph on design rationale, mathematical axioms, or
portability notes. Empty line above and below.>

- <Capability or invariant #1>
- <Capability or invariant #2>
"""
from __future__ import annotations
```

* **Single-line first sentence** — what the module is *for*, not what it contains.
* **No marketing prose** — keep language dense; cite math/principles where they exist; avoid breathless adjectives.
* **Closing bullet list** — listing invariant guarantees, ports, or formal properties a reader must respect.

If your module docstring starts with `# Copyright (c)` or "I am the X module", rewrite it.

---

## 2. Function and class docstrings

* Public functions: at minimum a one-line summary; if the function has any non-obvious parameter, include `Parameters:`, `Returns:`, and `Raises:` sections in numpy/sphinx style.
* Private helpers (`_name`): a single-line docstring or none if obvious.
* Class docstring: same three-part shape as modules, with `Attributes:` listed in the closing bullets.

Match the existing style in `loom/types.py` and `loom/config.py`.

---

## 3. Imports

Three groups separated by a single blank line, **in this order**:

```python
"""..."""
from __future__ import annotations        # ALWAYS first, after docstring

# 1. stdlib (alphabetical)
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

# 2. third-party (alphabetical)
import numpy as np
from pydantic import BaseModel, Field

# 3. internal loom* (alphabetical)
from loom.config import get_settings
from loom.types import NodeEndpointConfig
from loom.clothos.kernel.fs import ClothFS
```

Always end with `__all__ = [...]` on public modules. Always include `from __future__ import annotations` at the top.

---

## 4. Type hints

* **Mandatory** on every public symbol. `from __future__ import annotations` lets us use modern syntax on Python 3.10.
* Prefer **concrete types** over `Any` — write `Dict[str, int]` not `dict` (or use the lowercase style if you must be consistent with the surrounding code).
* Use `pydantic.BaseModel` for anything that crosses a layer boundary (see `pyproject.toml` `frozen=True` axiom).
* Use dataclasses for in-process data structures.

---

## 5. Naming

| Element | Convention | Example |
| --- | --- | --- |
| Modules | `snake_case.py` | `polymorphic_radix.py` |
| Packages (dirs) | `snake_case/` | `clothos/`, `radix/hexadecimal/` |
| Classes | `PascalCase` | `ClothFS`, `PolymorphicRadixEngine` |
| Functions / methods | `snake_case` | `to_dozenal`, `discover_nodes` |
| Module-level singletons | `lower_snake` | `settings`, `toolbox` |
| Constants | `UPPER_SNAKE` | `ASCII_DOZENAL_SYMBOMS`, `LOOM_VERSION` |
| Pydantic settings classes | `PascalCase`, suffix `Config` or `Settings` | `LoomSettings`, `TorqueSecurityConfig` |
| Public facades | `get_<thing>()` for accessor | `get_hal()`, `get_settings()`, `get_clothos_shell()` |

---

## 6. Cross-layer dependencies — the iron rule

Mirroring `DEVELOPER.md §1`:

```
presentation > agent/sdk/apps > clothos kernel > gateway/fabric/stitch/torque/si > radix/math > hardware/HAL > silicon (Rust)
```

A module in `loom/clothos/kernel/` may **not** import from `loom/si/`. A module in `loom/fabric/state/` may **not** import from `loom/clothos/agent/`. Reviewers block PRs that violate the direction.

If you need a missing capability upward, **add** it as a new module in the correct layer, or invert the dependency via an interface defined in the lower layer.

---

## 7. Tests (mirroring `tests/conftest.py`)

| Layer | Where | What |
| --- | --- | --- |
| Unit | `tests/unit/<loom-package>/test_<source_file>.py` | One test file per source file. Public symbols only. |
| Integration | `tests/integration/test_<scenario>.py` | E.g. `test_cluster_dual_gpu.py`. Cluster-level fakes only. |
| Contract | `tests/contract/test_<surface>.py` | HTTP API, CLI, MCP. Express the public *contract*, not implementation. |
| Crystallized KB | `tests/crystallized/` | The kernels under `clothos_root/crystallized_kb/` are also covered here. |

Test layout is set in `[tool.pytest.ini_options]` of `pyproject.toml`.

### Fixtures

* Fixtures live in `tests/conftest.py` (module-level) or `tests/<package>/conftest.py` (package-level).
* Common fixtures (defined once):
  * `temp_state_db` — fresh SQLite WAL DB in a `tmp_path`.
  * `mock_node_endpoint` — a `NodeEndpointConfig` factory.
  * `in_process_gateway` — starts a `TestClient(loom.fabric.dashboard.app)` on port 0.
* Test files *do not* omit `from __future__ import annotations`. They must be import-safe on Python 3.10+.

### Style

* One test per behavior, named `test_<unit>_<expected>_<when_condition>`.
* Prefer `with pytest.raises(...):` blocks with the smallest possible raising expression.
* Use `unittest.mock` patches (or the equivalent free functions) for cross-process or hardware fakes.

---

## 8. Concurrency

* `Ray` actors and `asyncio` are the two concurrency primitives. Pick the smallest one that works.
* Async functions end with `_async` only when there is also a sync counterpart; otherwise no suffix.
* GPU work runs through `loom.clothos.drivers` — never call CUDA/Vulkan/Metal APIs from elsewhere.

---

## 9. Logging

* Standard `logging.getLogger(__name__)`.
* No `print` in library code. CLI scripts and `__main__` blocks may use `rich.console.Console` or `print`.

---

## 10. Deprecation policy

When you move a public symbol:

1. Add a new canonical location.
2. Replace the *old* location with a 3-line shim that re-exports and emits `warnings.warn(DeprecationWarning, stacklevel=2)`.
3. Add the new location to `docs/architecture/MAP.md`.
4. Leave the deprecation shim in place for at least one minor release; remove only after the warnings stop firing in CI.

The shim file itself follows this shape exactly:

```python
"""
Deprecated module shim. New canonical location: loom.<pkg>.<new>.
"""
from __future__ import annotations
import warnings as _warnings

from loom.<pkg>.<new> import *  # noqa: F401,F403

_warnings.warn(
    "loom.<old> is deprecated; use loom.<pkg>.<new> instead.",
    DeprecationWarning,
    stacklevel=2,
)
```

---

## 11. Tools

Use `tools/clean_runtime_state.py` to prune gitignored runtime dirs safely (it asks for explicit confirmation per directory). Use `tools/refactor/migrate.py` to re-run idempotent structural migrations if you pulled changes that landed before the migration was complete.
