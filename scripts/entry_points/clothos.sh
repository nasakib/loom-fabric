#!/usr/bin/env bash
# Canonical ClothOS launcher for Linux/macOS.
#
# Equivalent to `python -m loom.cli.main`. Use this from desktop launchers,
# cron entries, or process supervisors. The repository-root directories with
# launch-clothos-linux.sh and launch-clothos-macos.sh are being deprecated
# in favor of this canonical entry point.

set -e
LOOM_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
export PYTHONHOME=
export PYTHONPATH="${LOOM_DIR}"
export VIRTUAL_ENV=
export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1
cd "${LOOM_DIR}"

if [ -x "${LOOM_DIR}/.venv/bin/python" ]; then
    PY="${LOOM_DIR}/.venv/bin/python"
else
    PY="$(command -v python3 || command -v python)"
fi

exec "${PY}" -m loom.cli.main "$@"
