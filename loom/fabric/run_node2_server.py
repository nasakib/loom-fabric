"""Node 2 server launcher.

Kept as a compatibility entry point for the existing deployment scripts. It no
longer kills every Python process or deletes state databases; lifecycle is owned
by :mod:`loom.autostart`.
"""

from __future__ import annotations

import json

from loom.autostart import FabricStartError, ensure_fabric


def main() -> int:
    try:
        state = ensure_fabric(quiet=False)
    except FabricStartError as exc:
        print(f"Failed to start the fabric: {exc}")
        print(f"Log: {exc.log_path}")
        return 1
    print(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
