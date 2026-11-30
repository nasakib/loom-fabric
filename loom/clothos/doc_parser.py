"""
Backward-compatibility shim for ``loom.clothos.doc_parser`` (`loom/clothos/doc_parser.py`).

Canonical location: :mod:`loom.clothos.text.doc_parser`. This module is preserved for one minor release. New code should import from the canonical location directly.
"""
from __future__ import annotations

import warnings as _warnings

from loom.clothos.text.doc_parser import *  # noqa: F401,F403

_warnings.warn(
    "loom.clothos.doc_parser is deprecated; use loom.clothos.text.doc_parser instead.",
    DeprecationWarning,
    stacklevel=2,
)
