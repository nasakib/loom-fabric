# Copyright (c) 2026 Najmos Sakib. All rights reserved.
# Proprietary and confidential. Commercial distribution prohibited.
#
# Part of Pillar 1 & 2: FABRIC / CLOTHOS / LOOM PRECISION TOOLCHAIN.
"""
Chisel Ablator — Surgical AST Extraction/Replacement & Context Compaction.

Mechanics:
- Thread-safe token compaction preserving code blocks, tables, and Torque/Security vault markers.
- Deterministic top-down AST extraction supporting dotted `ClassName.method_name` lookups and decorators.
- Syntax-verified surgical AST node replacement (`replace_ast_definition`).
"""

from __future__ import annotations

import ast
import logging
import re
import threading
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("loom.tools.chisel")

_TOKEN_PRESERVE_RE = re.compile(r"(__SOV_[A-Za-z0-9_]+__|<<SEC_[A-Za-z0-9_]+>>)")


class ChiselAblator:
    """Surgical token and AST ablation engine."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.cuts_executed: int = 0

    def ablate_context(
        self, text: str, max_chars: int = 4000, preserve_markers: Optional[List[str]] = None
    ) -> str:
        """Compact verbose prose while preserving code, tables, theorems, and vault markers."""
        with self._lock:
            self.cuts_executed += 1

        if len(text) <= max_chars:
            return text

        markers = preserve_markers or ["__SOV_", "<<SEC_", "```", "|", "Cycle #", "Theorem", "def ", "class "]
        lines = text.splitlines()
        preserved_lines: List[str] = []
        discarded_count = 0

        for line in lines:
            s = line.strip()
            if any(m in line for m in markers) or not s:
                preserved_lines.append(line)
            elif len(s) > 10 and not s.startswith(("-", "*", "#")):
                lower = s.lower()
                if any(lower.startswith(p) for p in ("sure,", "i understand,", "as an ai,", "hello,", "certainly,")):
                    discarded_count += 1
                    continue
                preserved_lines.append(line)
            else:
                preserved_lines.append(line)

        ablated = "\n".join(preserved_lines)
        if len(ablated) > max_chars:
            half = max_chars // 2
            head_end = half
            tail_start = len(ablated) - half
            # Never split inside a vault marker token
            for m in _TOKEN_PRESERVE_RE.finditer(ablated):
                if m.start() < head_end < m.end():
                    head_end = m.end()
                if m.start() < tail_start < m.end():
                    tail_start = m.start()
            ablated = ablated[:head_end] + "\n\n... [CHISELED INTERMEDIATE CONTEXT] ...\n\n" + ablated[tail_start:]

        logger.debug("Chisel sliced %d -> %d chars (%d lines pruned).", len(text), len(ablated), discarded_count)
        return ablated

    @staticmethod
    def _find_ast_span(tree: ast.Module, target_name: str) -> Optional[Tuple[int, int]]:
        parts = target_name.split(".")
        if len(parts) == 2:
            cls_name, method_name = parts
            for node in tree.body:
                if isinstance(node, ast.ClassDef) and node.name == cls_name:
                    for sub in node.body:
                        if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and sub.name == method_name:
                            decs = getattr(sub, "decorator_list", []) or []
                            start = min([d.lineno for d in decs], default=sub.lineno) - 1
                            end = getattr(sub, "end_lineno", sub.lineno)
                            return start, end
            return None

        def _search(body: List[ast.stmt]) -> Optional[Tuple[int, int]]:
            for node in body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == target_name:
                    decs = getattr(node, "decorator_list", []) or []
                    start = min([d.lineno for d in decs], default=node.lineno) - 1
                    end = getattr(node, "end_lineno", node.lineno)
                    return start, end
                if isinstance(node, ast.ClassDef):
                    nested = _search(node.body)
                    if nested is not None:
                        return nested
            return None

        return _search(tree.body)

    def slice_ast_definition(self, source_code: str, target_name: str) -> Optional[str]:
        """Extract a function, class, or `ClassName.method` definition (including decorators) via AST."""
        with self._lock:
            self.cuts_executed += 1
        try:
            tree = ast.parse(source_code)
            span = self._find_ast_span(tree, target_name)
            if span is None:
                return None
            lines = source_code.splitlines()
            return "\n".join(lines[span[0]:span[1]])
        except SyntaxError as exc:
            logger.warning("Chisel AST parse failed: %s", exc)
            return None

    def replace_ast_definition(self, source_code: str, target_name: str, replacement: str) -> str:
        """Surgically replace a function/class definition and syntax-validate the result via ast.parse."""
        with self._lock:
            self.cuts_executed += 1
        tree = ast.parse(source_code)
        span = self._find_ast_span(tree, target_name)
        if span is None:
            raise KeyError(f"AST definition '{target_name}' not found")
        lines = source_code.splitlines()
        new_lines = lines[:span[0]] + replacement.splitlines() + lines[span[1]:]
        updated = "\n".join(new_lines)
        if source_code.endswith("\n"):
            updated += "\n"
        ast.parse(updated)
        return updated

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {"cuts_executed": self.cuts_executed}
