"""Arbitrary Python execution is opt-in, not implied by the word sandbox."""

import pytest

from loom.clothos.text.code_interpreter import StatefulPythonSession
from loom.security import code_execution_enabled, require_code_execution


def test_code_execution_is_disabled_by_default(monkeypatch):
    monkeypatch.delenv("LOOM_ENABLE_CODE_EXEC", raising=False)
    assert not code_execution_enabled()
    with pytest.raises(PermissionError, match="LOOM_ENABLE_CODE_EXEC"):
        require_code_execution()


def test_interpreter_refuses_code_until_explicitly_enabled(tmp_path, monkeypatch):
    monkeypatch.delenv("LOOM_ENABLE_CODE_EXEC", raising=False)
    session = StatefulPythonSession(workspace_root=tmp_path)
    with pytest.raises(PermissionError):
        session.execute("print(2 + 2)")

    monkeypatch.setenv("LOOM_ENABLE_CODE_EXEC", "1")
    result = session.execute("print(2 + 2)")
    assert result["success"] is True
    assert result["stdout"] == "4"
