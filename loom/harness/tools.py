"""Workspace-scoped tools for the ClothOS harness.

Every tool resolves paths through :meth:`WorkspaceTools.resolve`, which keeps
operations inside the workspace unless the caller explicitly opts into
``danger-full-access``. Sensitive files (``.env``, SSH keys, cloud credentials)
are never readable, even in full-access mode.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

MAX_READ_BYTES = 512_000
MAX_WRITE_BYTES = 1_000_000
MAX_OUTPUT_CHARS = 20_000
MAX_GREP_MATCHES = 200
MAX_LIST_ENTRIES = 500

DENY_NAMES = {".env", ".env.local", ".npmrc", ".pypirc", "id_rsa", "id_ed25519", "credentials"}
DENY_DIRS = {".ssh", ".aws", ".azure", ".gnupg", ".kube"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".pytest_cache", ".ruff_cache"}

# Commands that are destructive at machine scope. Workspace-scoped commands are
# allowed; these are refused regardless of permission mode.
BLOCKED_COMMAND_PATTERNS = [
    r"\brm\s+(-[a-zA-Z]*\s+)*/(\s|$)",
    r"\bformat\s+[a-zA-Z]:",
    r"\bdiskpart\b",
    r"\bbcdedit\b",
    r"\bshutdown\b",
    r"\bmkfs(\.|\s)",
    r"Remove-Item\s+.*-Recurse.*(C:\\|/)$",
    r"\breg\s+delete\b",
]

SENSITIVE_ENV = (
    "LOOM_MASTER_TOKEN",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "HF_TOKEN",
    "HUGGING_FACE_HUB_TOKEN",
    "GITHUB_TOKEN",
    "AWS_SECRET_ACCESS_KEY",
    "AZURE_CLIENT_SECRET",
)


class ToolError(Exception):
    """Raised when a tool cannot satisfy a request safely."""


@dataclass
class ToolResult:
    ok: bool
    output: str
    meta: Dict[str, Any] = field(default_factory=dict)


def _truncate(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [truncated {len(text) - limit} chars]"


class WorkspaceTools:
    """File and shell tools pinned to one workspace root."""

    def __init__(
        self,
        root: Path | str,
        *,
        permission: str = "workspace-write",
        allow_commands: bool = True,
        command_timeout_s: int = 120,
    ) -> None:
        self.root = Path(root).expanduser().resolve()
        if not self.root.exists() or not self.root.is_dir():
            raise ToolError(f"workspace does not exist: {self.root}")
        if permission not in ("read-only", "workspace-write", "danger-full-access"):
            raise ToolError(f"unknown permission mode: {permission}")
        self.permission = permission
        self.allow_commands = allow_commands
        self.command_timeout_s = command_timeout_s
        self._extra_handlers: Dict[str, Callable[..., ToolResult]] = {}
        self._extra_schemas: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------ paths
    def resolve(self, raw: str, *, for_write: bool = False) -> Path:
        """Resolves *raw* against the workspace and enforces the safety rules."""
        if not isinstance(raw, str) or not raw.strip():
            raise ToolError("path must be a non-empty string")
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = self.root / candidate
        resolved = candidate.resolve()

        if any(part in DENY_DIRS for part in resolved.parts):
            raise ToolError(f"access to {resolved} is denied (sensitive directory)")
        if resolved.name in DENY_NAMES:
            raise ToolError(f"access to {resolved.name} is denied (sensitive file)")

        if self.permission != "danger-full-access":
            try:
                resolved.relative_to(self.root)
            except ValueError as exc:
                raise ToolError(
                    f"{resolved} is outside the workspace {self.root}; "
                    "use --permission danger-full-access to override"
                ) from exc

        if for_write and self.permission == "read-only":
            raise ToolError("workspace is read-only in this session")
        return resolved

    # ------------------------------------------------------------------ tools
    def read_file(self, path: str, start: int = 1, limit: int = 2000) -> ToolResult:
        target = self.resolve(path)
        if not target.is_file():
            raise ToolError(f"not a file: {target}")
        if target.stat().st_size > MAX_READ_BYTES:
            raise ToolError(f"file exceeds {MAX_READ_BYTES} bytes; read a range with grep")
        start = max(1, int(start))
        limit = max(1, int(limit))
        text = target.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        chunk = lines[start - 1 : start - 1 + limit]
        numbered = "\n".join(f"{start + i:>5}\t{line}" for i, line in enumerate(chunk))
        return ToolResult(
            ok=True,
            output=_truncate(numbered) or "[empty file]",
            meta={"path": str(target), "total_lines": len(lines), "shown": len(chunk)},
        )

    def write_file(self, path: str, content: str) -> ToolResult:
        if not isinstance(content, str):
            raise ToolError("content must be a string")
        data = content.encode("utf-8")
        if len(data) > MAX_WRITE_BYTES:
            raise ToolError(f"refusing to write more than {MAX_WRITE_BYTES} bytes")
        target = self.resolve(path, for_write=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(target, data)
        return ToolResult(ok=True, output=f"wrote {len(data)} bytes to {target}", meta={"path": str(target)})

    def edit_file(
        self, path: str, old_string: str, new_string: str, replace_all: bool = False
    ) -> ToolResult:
        if not old_string:
            raise ToolError("old_string must not be empty")
        target = self.resolve(path, for_write=True)
        if not target.is_file():
            raise ToolError(f"not a file: {target}")
        text = target.read_text(encoding="utf-8")
        count = text.count(old_string)
        if count == 0:
            raise ToolError("old_string not found")
        if count > 1 and not replace_all:
            raise ToolError(f"old_string appears {count} times; pass replace_all=true or add context")
        updated = text.replace(old_string, new_string) if replace_all else text.replace(old_string, new_string, 1)
        _atomic_write(target, updated.encode("utf-8"))
        return ToolResult(
            ok=True,
            output=f"replaced {count if replace_all else 1} occurrence(s) in {target}",
            meta={"path": str(target), "replacements": count if replace_all else 1},
        )

    def list_dir(self, path: str = ".") -> ToolResult:
        target = self.resolve(path)
        if not target.is_dir():
            raise ToolError(f"not a directory: {target}")
        entries: List[str] = []
        for item in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if item.name in SKIP_DIRS:
                continue
            suffix = "/" if item.is_dir() else ""
            entries.append(item.name + suffix)
            if len(entries) >= MAX_LIST_ENTRIES:
                entries.append("... [truncated]")
                break
        return ToolResult(ok=True, output="\n".join(entries) or "[empty directory]", meta={"path": str(target)})

    def grep(self, pattern: str, include: Optional[str] = None) -> ToolResult:
        try:
            regex = re.compile(pattern)
        except re.error as exc:
            raise ToolError(f"invalid regex: {exc}") from exc
        if not self.root.is_dir():
            raise ToolError(f"workspace is not a directory: {self.root}")
        matches: List[str] = []
        for file in _iter_files(self.root):
            if include and not fnmatch.fnmatch(file.name, include):
                continue
            try:
                if file.stat().st_size > MAX_READ_BYTES:
                    continue
                for number, line in enumerate(file.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                    if regex.search(line):
                        matches.append(f"{file.relative_to(self.root)}:{number}: {line.strip()[:200]}")
                        if len(matches) >= MAX_GREP_MATCHES:
                            matches.append("... [truncated]")
                            return ToolResult(ok=True, output="\n".join(matches))
            except (OSError, UnicodeDecodeError):
                continue
        return ToolResult(ok=True, output="\n".join(matches) or "[no matches]")

    def run_command(self, command: str, timeout_s: Optional[int] = None) -> ToolResult:
        if self.permission == "read-only":
            raise ToolError("commands are disabled in read-only mode")
        if not self.allow_commands:
            raise ToolError("commands are disabled by configuration")
        if not isinstance(command, str) or not command.strip():
            raise ToolError("command must be a non-empty string")
        for pattern in BLOCKED_COMMAND_PATTERNS:
            if re.search(pattern, command, flags=re.IGNORECASE):
                raise ToolError(f"command blocked by policy: {command[:120]}")

        argv = _shell_argv(command)
        env = {k: v for k, v in os.environ.items() if k not in SENSITIVE_ENV}
        env["PYTHONIOENCODING"] = "utf-8"
        timeout = timeout_s or self.command_timeout_s
        try:
            completed = subprocess.run(
                argv,
                cwd=str(self.root),
                env=env,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ToolError(f"command timed out after {timeout}s") from exc
        output = (completed.stdout or "") + (completed.stderr or "")
        body = f"exit={completed.returncode}\n{output.strip()}"
        return ToolResult(
            ok=completed.returncode == 0,
            output=_truncate(body),
            meta={"exit_code": completed.returncode, "tz": timeout},
        )

    # ------------------------------------------------------------- registry
    def register(self, name: str, handler: Callable[..., ToolResult], schema: Dict[str, Any]) -> None:
        """Adds a domain tool to this workspace instance."""
        self._extra_handlers[name] = handler
        self._extra_schemas.append(schema)

    def schemas(self) -> List[Dict[str, Any]]:
        return list(TOOL_SCHEMAS) + list(self._extra_schemas)

    def execute(self, name: str, arguments: Any) -> str:
        """Executes a tool by name, returning text for the model (never raises)."""
        try:
            if isinstance(arguments, str):
                arguments = json.loads(arguments or "{}")
            if not isinstance(arguments, dict):
                raise ToolError("arguments must be a JSON object")
            handler = self._handlers().get(name)
            if handler is None:
                raise ToolError(f"unknown tool: {name}")
            result = handler(**arguments)
            return result.output
        except ToolError as exc:
            return f"ERROR: {exc}"
        except TypeError as exc:
            return f"ERROR: bad arguments for {name}: {exc}"
        except Exception as exc:  # noqa: BLE001 - surfaced to the model
            return f"ERROR: {type(exc).__name__}: {exc}"

    def _handlers(self) -> Dict[str, Callable[..., ToolResult]]:
        return {
            "read_file": self.read_file,
            "write_file": self.write_file,
            "edit_file": self.edit_file,
            "list_dir": self.list_dir,
            "grep": self.grep,
            "run_command": self.run_command,
            **self._extra_handlers,
        }


TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a UTF-8 text file inside the workspace, with line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Workspace-relative or absolute path."},
                    "start": {"type": "integer", "description": "First line (1-based)."},
                    "limit": {"type": "integer", "description": "Maximum lines to return."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or replace a text file inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Replace an exact string in a file, like a precise patch.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_string": {"type": "string"},
                    "new_string": {"type": "string"},
                    "replace_all": {"type": "boolean"},
                },
                "required": ["path", "old_string", "new_string"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_dir",
            "description": "List a directory inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep",
            "description": "Search workspace files with a regular expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "include": {"type": "string", "description": "Optional glob such as *.py"},
                },
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command in the workspace and return exit code and output.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "timeout_s": {"type": "integer"},
                },
                "required": ["command"],
            },
        },
    },
]


def _atomic_write(target: Path, data: bytes) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(temp_name, target)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)
        raise


def _iter_files(root: Path) -> Sequence[Path]:
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            yield Path(current) / name


def _shell_argv(command: str) -> List[str]:
    if os.name == "nt":
        shell = shutil.which("pwsh") or shutil.which("powershell")
        if not shell:
            raise ToolError("no PowerShell available")
        return [shell, "-NoProfile", "-NonInteractive", "-Command", command]
    return ["bash", "-lc", command]