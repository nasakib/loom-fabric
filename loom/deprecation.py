"""
loom.deprecation
================
Central registry for Loom's deprecation warning classes.

Public warning hierarchy
------------------------

``DeprecationWarning`` (Python built-in)
    The base class every Loom deprecation warning inherits from.  Tests that
    want *all* Loom deprecations to error should filter on this directly.

``RemovedInLoom05Warning(DeprecationWarning)``
    Raised by sites that are scheduled for removal in loom 0.5 and onward.
    The 0.4 → 0.5 cadency is tracked via::

        pyproject.toml
        [tool.pytest.ini_options]
        filterwarnings = [
            "error::loom.deprecation.RemovedInLoom05Warning",
        ]

Importing any submodule that emits this warning surfaces it; shipping the
class here keeps the pyproject filterwarnings entry stable and discoverable.

Earlier loom releases used ad-hoc ``warnings.warn`` calls; the canonical
location for this hierarchy is now :mod:`loom.deprecation`.
"""
from __future__ import annotations


class RemovedInLoom05Warning(DeprecationWarning):
    """Marker for APIs scheduled for removal in loom 0.5+.

    Subclass of :class:`DeprecationWarning` so that downstream tools that
    filter on the built-in (e.g. ``-W error::DeprecationWarning``) continue
    to see it; tests can opt in to *only* the 0.5-removal warnings via the
    pyproject filterwarnings entry documented at the top of this module.
    """


__all__ = ["RemovedInLoom05Warning"]
