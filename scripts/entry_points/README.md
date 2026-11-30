# Entry Points (`scripts/entry_points/`)

Canonical launcher shims for invoking the stitched "ClothOS" command surface
from any shell. New entry points are added here, not at the repository root.

| File              | Platform          | Calls                                |
| :---------------- | :---------------- | :----------------------------------- |
| `clothos.bat`     | Windows (`cmd`)   | `python -m loom.cli.main`            |
| `clothos.cmd`     | Windows (`cmd`)   | (alias of `clothos.bat`, retained for legacy callers) |
| `clothos.ps1`     | Windows PowerShell| `python -m loom.cli.main`            |
| `clothos.sh`      | Linux / macOS     | `python3 -m loom.cli.main`           |
| `clothos.py`      | Any (Python)      | `runpy.run_module("loom.cli.main")`  |

The 27 `.bat` / `.cmd` / `.ps1` files that previously lived at the
repository root are being phased out in favor of these canonical
launchers. They currently still exist for backwards compatibility; treat
them as deprecated.

## Why a folder

This folder is itself a path-stable location: an external Toolchain that
needs to "start ClothOS" can read `scripts/entry_points/<os>.{ext}` and
spawn it without parsing the chaotic mash-up at the repository root. CI
and packaging tools do the same.

## Verification

```powershell
$ .venv\Scripts\Activate.ps1
$ python -m scripts.entry_points.clothos --help
```
