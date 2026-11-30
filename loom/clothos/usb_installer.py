"""
Backward-compatibility shim for ``loom.clothos.usb_installer`` (`loom/clothos/usb_installer.py`).

Canonical location: :mod:`loom.clothos.boot.usb_installer`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.boot.usb_installer import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.usb_installer is deprecated; use loom.clothos.boot.usb_installer instead.",
    DeprecationWarning,
    stacklevel=2,
)
