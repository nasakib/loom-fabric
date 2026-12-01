"""loomcode: a small coding-agent CLI for ClothOS.

Examples:
    loomcode -p "add a test for the allocator"
    loomcode --model qwen2.5:7b --permission read-only -p "explain loom/harness/agent.py"
    loomcode                    # interactive session
    loomcode --resume 20261130-101500-ab12cd
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer

from loom.harness.agent import AgentError, HarnessAgent
from loom.harness.config import PERMISSIONS, HarnessConfig, load_config
from loom.harness.provider import OllamaProvider, ProviderError
from loom.harness.session import SessionStore
from loom.harness.tools import ToolError, WorkspaceTools

app = typer.Typer(add_completion=False, help="Loom coding harness (agent loop over local Ollama models).")


def _print_event(event: Dict[str, Any]) -> None:
    kind = event.get("type")
    if kind == "tool_call":
        name = event.get("name", "?")
        args = event.get("arguments") or {}
        summary = ", ".join(f"{k}={str(v)[:60]!r}" for k, v in list(args.items())[:3])
        print(f"  -> {name}({summary})", flush=True)
    elif kind == "tool_result":
        text = (event.get("text") or "").strip().splitlines()
        preview = text[0] if text else ""
        print(f"     {preview[:160]}", flush=True)
    elif kind == "assistant":
        print(event.get("text", ""), flush=True)


def _build_agent(config: HarnessConfig, session: Optional[Any]) -> HarnessAgent:
    provider = OllamaProvider(
        base_url=config.base_url,
        model=config.model,
        timeout_s=config.request_timeout_s,
        temperature=config.temperature,
    )
    if not provider.health():
        raise ProviderError(f"Ollama is not reachable at {config.base_url}. Start it with 'ollama serve'.")
    tools = WorkspaceTools(
        config.workspace,
        permission=config.permission,
        allow_commands=config.allow_commands,
        command_timeout_s=config.command_timeout_s,
    )
    return HarnessAgent(provider, tools, config, session=session, on_event=_print_event)


def _session_store(config: HarnessConfig) -> SessionStore:
    return SessionStore(config.session_dir)


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    prompt: Optional[str] = typer.Option(None, "-p", "--prompt", help="Run one prompt and exit."),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="Ollama model name."),
    workspace: Optional[Path] = typer.Option(None, "--workspace", "-w", help="Workspace root (default: cwd)."),
    permission: Optional[str] = typer.Option(None, "--permission", help="read-only | workspace-write | danger-full-access."),
    resume: Optional[str] = typer.Option(None, "--resume", help="Resume a session id."),
    max_steps: Optional[int] = typer.Option(None, "--max-steps", help="Tool-loop step limit."),
    list_sessions: bool = typer.Option(False, "--sessions", help="List recent sessions and exit."),
    list_models: bool = typer.Option(False, "--models", help="List installed Ollama models and exit."),
    tui: bool = typer.Option(False, "--tui", help="Launch the full-screen terminal UI."),
) -> None:
    if ctx.invoked_subcommand is not None:
        return
    if permission is not None and permission not in PERMISSIONS:
        raise typer.BadParameter(f"permission must be one of {PERMISSIONS}")

    config = load_config().with_overrides(
        model=model,
        workspace=workspace,
        permission=permission,
        max_steps=max_steps,
    )
    store = _session_store(config)

    if list_models:
        try:
            for name in OllamaProvider(base_url=config.base_url).list_models():
                print(name)
        except ProviderError as exc:
            typer.echo(str(exc), err=True)
            raise typer.Exit(code=1) from exc
        raise typer.Exit(code=0)

    if list_sessions:
        for item in store.list():
            print(item.session_id, item.path.name)
        raise typer.Exit(code=0)

    try:
        session = store.open(resume, config.model, config.workspace) if resume else store.create(config.model, config.workspace)
    except FileNotFoundError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc

    if tui and not prompt:
        try:
            from loom.harness.tui import LoomTUI
        except ImportError as exc:
            typer.echo("Textual is not installed; run: pip install -e .[tui]", err=True)
            raise typer.Exit(code=1) from exc
        LoomTUI(config, session, store).run()
        raise typer.Exit(code=0)

    try:
        agent = _build_agent(config, session)
    except (ProviderError, ToolError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc

    print(f"[loomcode] session {session.session_id} | model {config.model} | permission {config.permission}")
    print(f"[loomcode] workspace {config.workspace}")

    if prompt:
        try:
            result = agent.run(prompt, history=session.history())
        except AgentError as exc:
            typer.echo(f"error: {exc}", err=True)
            raise typer.Exit(code=1) from exc
        if not result.text.strip():
            typer.echo("error: model returned an empty final answer", err=True)
            raise typer.Exit(code=1)
        raise typer.Exit(code=0)

    history: List[Dict[str, Any]] = session.history()
    while True:
        try:
            line = input("loom> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line in ("/exit", "/quit", "/q"):
            break
        if line == "/help":
            print("commands: /exit  /tools  /session  /model <name>  /clear")
            continue
        if line == "/tools":
            for schema in agent.tools.schemas():
                print("-", schema["function"]["name"], "-", schema["function"]["description"])
            continue
        if line == "/session":
            print(session.path)
            continue
        if line == "/clear":
            history = []
            print("history cleared (transcript kept)")
            continue
        if line.startswith("/model "):
            name = line.split(" ", 1)[1].strip()
            config = config.with_overrides(model=name)
            try:
                agent = _build_agent(config, session)
            except (ProviderError, ToolError) as exc:
                print(f"error: {exc}")
            else:
                print(f"model -> {name}")
            continue
        try:
            result = agent.run(line, history=history)
        except AgentError as exc:
            print(f"error: {exc}")
            continue
        if result.text.strip():
            history.append({"role": "user", "content": line})
            history.append({"role": "assistant", "content": result.text})


def main() -> None:
    """Console-script entry point."""
    app()


if __name__ == "__main__":
    main()
