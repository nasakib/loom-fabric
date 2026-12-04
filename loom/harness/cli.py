"""weft: the Loom Fabric coding-agent CLI for ClothOS.

Examples:
    weft -p "add a test for the allocator"
    weft --model qwen2.5:7b --permission read-only -p "explain loom/harness/agent.py"
    weft                        # interactive session
    weft --resume 20261130-101500-ab12cd
    weft --provider ryzen -p "summarize this module"
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import typer

from loom import brand
from loom.harness.agent import AgentError, HarnessAgent
from loom.harness.config import CONFIG_PATH, PERMISSIONS, HarnessConfig, load_config, parse_providers
from loom.harness.endpoint import openai_env, resolve_endpoint
from loom.harness.provider import ProviderError, build_provider, write_api_key
from loom.harness.session import SessionStore
from loom.harness.tools import ToolError, WorkspaceTools

app = typer.Typer(
    name=brand.SLUG,
    add_completion=False,
    help=f"{brand.PRODUCT} — {brand.TAGLINE}: agent loop over local or hosted models.",
)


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


def _pick_model(provider_name: str, candidates: List[str]) -> str:
    """Interactively selects a model id from a provider's catalogue."""
    shown = candidates[:40]
    print(f"{provider_name}: {len(candidates)} models")
    for index, model_name in enumerate(shown, 1):
        print(f"  {index:>2}. {model_name}")
    if len(candidates) > len(shown):
        print(f"  ... {len(candidates) - len(shown)} more (use --filter or --model)")
    if not (sys.stdin and sys.stdin.isatty()):
        typer.echo("non-interactive: pass --model <id> from the list above", err=True)
        raise typer.Exit(code=2)
    answer = input("model number or exact id: ").strip()
    if not answer:
        typer.echo("error: no model selected", err=True)
        raise typer.Exit(code=2)
    if answer.isdigit():
        index = int(answer)
        if 1 <= index <= len(shown):
            return shown[index - 1]
    if answer in candidates:
        return answer
    typer.echo(f"error: {answer!r} is not in the list", err=True)
    raise typer.Exit(code=2)


def _build_agent(config: HarnessConfig, session: Optional[Any]) -> HarnessAgent:
    provider = build_provider(config)
    spec, _ = config.resolve_provider()
    if not provider.health():
        if spec.type == "openai":
            key_hint = spec.key_env or "an API key"
            raise ProviderError(
                f"{config.provider}: endpoint rejected the request. Check {key_hint} "
                f"or write the key to {config.key_file_for()}, and confirm the account has credits."
            )
        raise ProviderError(f"Ollama is not reachable at {spec.base_url}. Start it with 'ollama serve'.")
    tools = WorkspaceTools(
        config.workspace,
        permission=config.permission,
        allow_commands=config.allow_commands,
        command_timeout_s=config.command_timeout_s,
    )
    from loom.harness.loom_tools import register_loom_tools

    register_loom_tools(tools)
    return HarnessAgent(provider, tools, config, session=session, on_event=_print_event)


def _session_store(config: HarnessConfig) -> SessionStore:
    return SessionStore(config.session_dir)


@app.command("set-key")
def set_key(
    path: Optional[Path] = typer.Option(None, "--file", help="Key file (default: the provider's key_file)."),
    provider: str = typer.Option("openrouter", "--provider", help="Provider whose key file to write."),
) -> None:
    """Store a provider API key with hidden input."""
    import getpass

    config = load_config()
    if provider not in config.providers:
        typer.echo(f"error: unknown provider {provider!r}; configured: {sorted(config.providers)}", err=True)
        raise typer.Exit(code=1)
    if sys.stdin is not None and not sys.stdin.isatty():
        key = sys.stdin.readline().strip()
    else:
        key = getpass.getpass(f"{provider} API key (hidden): ").strip()
    if not key:
        typer.echo("error: empty key", err=True)
        raise typer.Exit(code=1)
    if provider == "openrouter" and not key.startswith("sk-or-"):
        typer.echo("warning: OpenRouter keys usually start with 'sk-or-'", err=True)
    try:
        target = write_api_key(key, path or config.key_file_for(provider))
    except ProviderError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"stored {provider} key in {target}")


@app.command("add-provider")
def add_provider(
    name: str = typer.Argument(..., help="Provider name, e.g. deepseek."),
    type: str = typer.Option("openai", "--type", help="ollama | openai."),
    base_url: str = typer.Option("", "--base-url", help="Endpoint root, e.g. https://api.deepseek.com/v1."),
    model: str = typer.Option("", "--model", help="Default model for this provider."),
    key_env: str = typer.Option("", "--key-env", help="Environment variable holding the key."),
    key_file: Optional[str] = typer.Option(None, "--key-file", help="Key file path."),
    use: bool = typer.Option(False, "--use", help="Also make it the active provider."),
) -> None:
    """Add or update a provider in the harness config."""
    cfg_path = Path(os.environ.get("LOOM_HARNESS_CONFIG") or CONFIG_PATH)
    raw: Dict[str, Any] = {}
    if cfg_path.exists():
        raw = json.loads(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            typer.echo(f"error: {cfg_path} must contain a JSON object", err=True)
            raise typer.Exit(code=1)

    entry: Dict[str, Any] = {"type": type}
    for field_name, value in (("base_url", base_url), ("model", model), ("key_env", key_env), ("key_file", key_file)):
        if value:
            entry[field_name] = value

    providers = raw.setdefault("providers", {})
    if not isinstance(providers, dict):
        typer.echo(f"error: {cfg_path}: providers must be an object", err=True)
        raise typer.Exit(code=1)
    merged = {**providers.get(name, {}), **entry}
    providers[name] = merged
    if use:
        raw["provider"] = name

    try:
        parsed = parse_providers(providers)
    except ValueError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    if not merged.get("model"):
        try:
            probe = HarnessConfig(provider=name, model="discovery", providers=parsed)
            candidates = build_provider(probe).list_models()
        except (ProviderError, ValueError) as exc:
            typer.echo(f"note: no model set and discovery failed: {exc}", err=True)
            candidates = []
        if candidates:
            chosen = _pick_model(name, candidates)
            providers[name] = {**merged, "model": chosen}
            typer.echo(f"model -> {chosen}")

    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    typer.echo(f"provider {name!r} written to {cfg_path}")


@app.command("about")
def show_about() -> None:
    """Show brand, version, license, and credits."""
    print(brand.about())


@app.command("env")
def show_env(
    as_json: bool = typer.Option(False, "--json", help="Emit the snapshot as JSON."),
) -> None:
    """Report local GPU, RAM, git, Ollama, gateway, and peer state."""
    from loom.harness.environment import render, snapshot

    snap = snapshot(Path.cwd())
    typer.echo(json.dumps(snap.to_dict(), indent=2) if as_json else render(snap))

@app.command("context")
def context_command(
    clear: bool = typer.Option(False, "--clear", help="Delete the stored context for this workspace."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON."),
) -> None:
    """Show or clear the SI context (tab, task, chat) for this workspace."""
    from loom.context.store import SIContextStore

    store = SIContextStore()
    workspace = Path.cwd()
    if clear:
        store.clear(workspace)
        typer.echo(f"cleared SI context for {workspace}")
        return
    context = store.load(workspace)
    if as_json:
        typer.echo(json.dumps(context, indent=2))
        return
    if not context:
        typer.echo("no SI context for this workspace")
        return
    typer.echo(f"task       {context.get('task') or '-'}")
    typer.echo(f"tab        {context.get('active_tab') or '-'} ({context.get('active_chapter') or '-'})")
    typer.echo(f"chat       {len(context.get('chat') or [])} message(s)")
    typer.echo(f"updated    {context.get('updated') or '-'}")

@app.command("models")
def list_provider_models(
    provider: Optional[str] = typer.Option(None, "--provider", help="Provider name (default: active)."),
    filter_text: Optional[str] = typer.Option(None, "--filter", "-f", help="Only ids containing this text."),
    limit: int = typer.Option(0, "--limit", help="Maximum entries to print (0 = all)."),
    as_json: bool = typer.Option(False, "--json", help="Emit a JSON array."),
) -> None:
    """List models offered by a provider."""
    try:
        config = load_config().with_overrides(provider=provider)
        names = build_provider(config).list_models()
    except (ProviderError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    if filter_text:
        needle = filter_text.casefold()
        names = [item for item in names if needle in item.casefold()]
    if limit:
        names = names[:limit]
    if as_json:
        print(json.dumps(names, indent=2))
    else:
        for item in names:
            print(item)


@app.command("endpoint")
def show_endpoint(
    provider: Optional[str] = typer.Option(None, "--provider", help="Provider name (default: active)."),
    as_json: bool = typer.Option(False, "--json", help="Emit JSON."),
    env: bool = typer.Option(False, "--env", help="Emit OPENAI_* environment lines."),
    write: bool = typer.Option(False, "--write", help="Write ~/.loom/backend.json for other components."),
) -> None:
    """Print the resolved backend so other Loom components share it."""
    try:
        config = load_config().with_overrides(provider=provider)
        endpoint = resolve_endpoint(config)
    except (ProviderError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=1) from exc
    if write:
        target = Path.home() / ".loom" / "backend.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(endpoint.to_dict(), indent=2) + "\n", encoding="utf-8")
        typer.echo(f"wrote {target}")
    if as_json:
        print(json.dumps(endpoint.to_dict(), indent=2))
    elif env:
        for key, value in openai_env(endpoint).items():
            print(f"{key}={value}")
    else:
        print(f"provider {endpoint.provider} ({endpoint.type})")
        print(f"model    {endpoint.model}")
        print(f"url      {endpoint.chat_url}")
        if endpoint.key_env:
            print(f"key      undefined or {endpoint.key_file}")


@app.command("providers")
def list_providers(
    check: bool = typer.Option(True, "--check/--no-check", help="Ping each configured endpoint."),
) -> None:
    """List configured providers, models, and health."""
    config = load_config()
    for name in sorted(config.providers):
        spec = config.providers[name]
        model = config.model if (name == config.provider and config.model) else spec.model
        status = "-"
        if check:
            try:
                candidate = build_provider(config, name)
                status = "ok" if candidate.health() else "no answer"
            except ProviderError as exc:
                status = str(exc)[:70]
        marker = "*" if name == config.provider else " "
        print(f"{marker} {name:<14} {spec.type:<7} {model:<44} {status}")


from loom.harness.fourier_cmd import app as fourier_app

app.add_typer(fourier_app, name="fourier")


@app.callback(invoke_without_command=True)
def run(
    ctx: typer.Context,
    prompt: Optional[str] = typer.Option(None, "-p", "--prompt", help="Run one prompt and exit."),
    model: Optional[str] = typer.Option(
        None, "--model", "-m", help="Model id for the active provider."
    ),
    provider: Optional[str] = typer.Option(
        None, "--provider", help="Configured provider name (ollama, openrouter, ...)."
    ),
    workspace: Optional[Path] = typer.Option(None, "--workspace", "-w", help="Workspace root (default: cwd)."),
    permission: Optional[str] = typer.Option(
        None, "--permission", help="read-only | workspace-write | danger-full-access."
    ),
    resume: Optional[str] = typer.Option(None, "--resume", help="Resume a session id."),
    max_steps: Optional[int] = typer.Option(None, "--max-steps", help="Tool-loop step limit."),
    list_sessions: bool = typer.Option(False, "--sessions", help="List recent sessions and exit."),
    list_models: bool = typer.Option(False, "--models", help="List models for the active provider and exit."),
    tui: bool = typer.Option(False, "--tui", help="Launch the full-screen terminal UI."),
    version: bool = typer.Option(False, "--version", "-V", is_eager=True, help="Show version and exit."),
) -> None:
    if ctx.invoked_subcommand is not None:
        return
    if version:
        print(brand.banner())
        raise typer.Exit(code=0)
    if permission is not None and permission not in PERMISSIONS:
        raise typer.BadParameter(f"permission must be one of {PERMISSIONS}")
    try:
        config = load_config().with_overrides(
            provider=provider,
            model=model,
            workspace=workspace,
            permission=permission,
            max_steps=max_steps,
        )
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    store = _session_store(config)

    if list_models:
        try:
            for name in build_provider(config).list_models():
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
        session = (
            store.open(resume, config.active_model, config.workspace, provider=config.provider)
            if resume
            else store.create(config.active_model, config.workspace, provider=config.provider)
        )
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

    print(
        brand.session_header(
            session_id=session.session_id,
            provider=config.provider,
            model=config.active_model,
            permission=config.permission,
            workspace=config.workspace,
        )
    )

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
            line = input(brand.prompt()).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not line:
            continue
        if line in ("/exit", "/quit", "/q"):
            break
        if line == "/help":
            print(
                f"{brand.PRODUCT} commands: /exit  /tools  /session  /model <name>  "
                "/providers  /provider <name>  /about  /clear"
            )
            continue
        if line == "/tools":
            for schema in agent.tools.schemas():
                print("-", schema["function"]["name"], "-", schema["function"]["description"])
            continue
        if line == "/about":
            print(brand.about())
            continue
        if line == "/session":
            print(session.path)
            continue
        if line == "/clear":
            history = []
            print("history cleared (transcript kept)")
            continue
        if line == "/providers":
            for provider_name in sorted(config.providers):
                spec = config.providers[provider_name]
                marker = "*" if provider_name == config.provider else " "
                model = (
                    config.active_model
                    if provider_name == config.provider
                    else spec.model
                )
                print(f"{marker} {provider_name:<14} {spec.type:<7} {model:<44} {spec.base_url}")
            continue
        if line.startswith("/provider "):
            name = line.split(" ", 1)[1].strip()
            if name not in config.providers:
                print(f"unknown provider {name!r}; configured: {', '.join(sorted(config.providers))}")
                continue
            previous = config
            config = config.with_overrides(provider=name, model="")
            try:
                agent = _build_agent(config, session)
            except (ProviderError, ToolError) as exc:
                config = previous
                print(f"error: {exc}")
            else:
                print(f"provider -> {name} ({config.active_model})")
            continue
        if line.startswith("/model "):
            name = line.split(" ", 1)[1].strip()
            previous = config
            config = config.with_overrides(model=name)
            try:
                agent = _build_agent(config, session)
            except (ProviderError, ToolError) as exc:
                config = previous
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
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass
    try:
        app(prog_name=brand.SLUG)
    except TypeError:
        app()


if __name__ == "__main__":
    main()
