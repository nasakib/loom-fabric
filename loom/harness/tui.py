"""Full-screen terminal UI for the Loom harness (Textual).

Launch with 'loomcode --tui'. The TUI is a thin shell over the same agent loop
used by the line-mode CLI: same tools, same permission model, same sessions.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from rich.markup import escape
from textual import work
from textual.app import App, ComposeResult
from textual.widgets import Footer, Header, Input, RichLog, Static

from loom import brand
from loom.harness.agent import AgentError, HarnessAgent
from loom.harness.config import HarnessConfig
from loom.harness.provider import ProviderError, build_provider
from loom.harness.session import Session, SessionStore
from loom.harness.tools import ToolError, WorkspaceTools


class LoomTUI(App[None]):
    """Interactive coding session with a scrolling transcript."""

    TITLE = brand.PRODUCT
    SUB_TITLE = f"{brand.COMPANY} · {brand.TAGLINE}"
    BINDINGS = [
        ("ctrl+q", "quit", "Quit"),
        ("ctrl+l", "clear_log", "Clear"),
    ]

    CSS = """
    #status {
        height: 1;
        padding: 0 1;
        background: #2A1F45;
        color: #D9CFFF;
    }
    #log {
        height: 1fr;
        border: round #7C5CFF;
        padding: 0 1;
    }
    #prompt {
        dock: bottom;
        height: 3;
        border: tall #7C5CFF;
    }
    """

    def __init__(self, config: HarnessConfig, session: Session, store: SessionStore) -> None:
        super().__init__()
        self.config = config
        self.session = session
        self.store = store
        self.history: List[Dict[str, Any]] = session.history()
        self.agent: Optional[HarnessAgent] = None
        self.busy = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static(self._status_text(), id="status")
        yield RichLog(id="log", wrap=True, markup=True, highlight=False)
        yield Input(placeholder=f"Ask {brand.PRODUCT}, or /help", id="prompt")
        yield Footer()

    def on_mount(self) -> None:
        self._log(f"[bold]session[/] {self.session.session_id}  [dim]{self.session.path}[/]")
        self._log("[dim]Type /help for commands. Ctrl+Q quits.[/dim]")
        self.query_one("#prompt", Input).focus()

    def _status_text(self) -> str:
        return (
            f"provider [bold]{escape(self.config.provider)}[/]  "
            f"model [bold]{escape(self.config.active_model)}[/]  "
            f"permission [bold]{self.config.permission}[/]  "
            f"workspace [dim]{escape(str(self.config.workspace))}[/]"
        )

    def _log(self, markup: str) -> None:
        self.query_one("#log", RichLog).write(markup)

    def _refresh_status(self) -> None:
        self.query_one("#status", Static).update(self._status_text())

    def _ensure_agent(self) -> HarnessAgent:
        if self.agent is not None:
            return self.agent
        provider = build_provider(self.config)
        spec, _ = self.config.resolve_provider()
        if not provider.health():
            if spec.type == "openai":
                raise ProviderError(
                    f"{self.config.provider}: endpoint rejected the request "
                    f"(key: {spec.key_env or self.config.key_file_for()})"
                )
            raise ProviderError(f"Ollama is not reachable at {spec.base_url}")
        tools = WorkspaceTools(
            self.config.workspace,
            permission=self.config.permission,
            allow_commands=self.config.allow_commands,
            command_timeout_s=self.config.command_timeout_s,
        )
        from loom.harness.loom_tools import register_loom_tools

        register_loom_tools(tools)
        self.agent = HarnessAgent(provider, tools, self.config, session=self.session, on_event=self._event)
        return self.agent

    def _event(self, event: Dict[str, Any]) -> None:
        self.call_from_thread(self._render_event, event)

    def _render_event(self, event: Dict[str, Any]) -> None:
        kind = event.get("type")
        if kind == "tool_call":
            arguments = str(event.get("arguments", {}))
            self._log(f"[cyan]→ {event.get('name')}[/] [dim]{escape(arguments[:160])}[/]")
        elif kind == "tool_result":
            first = (event.get("text") or "").strip().splitlines()
            preview = first[0] if first else ""
            self._log(f"  [dim]{escape(preview[:200])}[/]")
        elif kind == "assistant":
            text = (event.get("text") or "").strip()
            if text:
                self._log(f"[bold green]Loom[/] {escape(text)}")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        text = event.value.strip()
        event.input.value = ""
        if not text or self.busy:
            return
        if text.startswith("/"):
            self._command(text)
            return
        self._start(text)

    def _start(self, text: str) -> None:
        self.busy = True
        self.query_one("#prompt", Input).disabled = True
        self._log(f"[bold blue]you[/] {escape(text)}")
        self._run(text)

    @work(thread=True, exclusive=True)
    def _run(self, text: str) -> None:
        try:
            agent = self._ensure_agent()
            result = agent.run(text, history=self.history)
        except (ProviderError, ToolError, AgentError) as exc:
            self.call_from_thread(self._log, f"[red]{escape(str(exc))}[/]")
            self.call_from_thread(self._finish, None)
            return
        except Exception as exc:  # noqa: BLE001 - surfaced in the transcript
            self.call_from_thread(self._log, f"[red]{type(exc).__name__}: {escape(str(exc))}[/]")
            self.call_from_thread(self._finish, None)
            return
        self.call_from_thread(self._finish, (text, result.text))

    def _finish(self, exchange: Optional[tuple[str, str]]) -> None:
        if exchange and exchange[1].strip():
            self.history.append({"role": "user", "content": exchange[0]})
            self.history.append({"role": "assistant", "content": exchange[1]})
        self.busy = False
        prompt = self.query_one("#prompt", Input)
        prompt.disabled = False
        prompt.focus()

    def _command(self, text: str) -> None:
        name, _, argument = text.partition(" ")
        argument = argument.strip()
        if name in ("/exit", "/quit", "/q"):
            self.exit()
        elif name == "/help":
            self._log(
                "[bold]commands[/]  /tools  /session  /env  /model <name>  /permission <mode>  "
                "/providers  /provider <name>  /about  /clear  /exit"
            )
        elif name == "/about":
            self._log(escape(brand.about()))
        elif name == "/providers":
            for provider_name in sorted(self.config.providers):
                spec = self.config.providers[provider_name]
                marker = "*" if provider_name == self.config.provider else " "
                self._log(
                    f"[dim]{marker}[/] [cyan]{escape(provider_name)}[/] "
                    f"[dim]{escape(spec.type)} · {escape(spec.model)} · {escape(spec.base_url)}[/]"
                )
        elif name == "/provider" and argument:
            if argument not in self.config.providers:
                self._log(f"[red]unknown provider: {escape(argument)}[/]")
                return
            previous = self.config
            self.config = self.config.with_overrides(provider=argument, model="")
            self.agent = None
            try:
                self._ensure_agent()
            except (ProviderError, ToolError) as exc:
                self.config = previous
                self.agent = None
                self._log(f"[red]{escape(str(exc))}[/]")
                return
            self._refresh_status()
            self._log(f"[green]provider → {escape(argument)} ({escape(self.config.active_model)})[/]")
        elif name == "/session":
            self._log(f"[dim]{escape(str(self.session.path))}[/]")
        elif name == "/env":
            from loom.harness.environment import render, snapshot

            self._log(escape(render(snapshot(self.config.workspace))))
        elif name == "/clear":
            self.query_one("#log", RichLog).clear()
        elif name == "/model" and argument:
            self.config = self.config.with_overrides(model=argument)
            self.agent = None
            self._refresh_status()
            self._log(f"[green]model → {escape(argument)}[/]")
        elif name == "/permission" and argument:
            try:
                self.config = self.config.with_overrides(permission=argument)
            except ValueError as exc:
                self._log(f"[red]{escape(str(exc))}[/]")
                return
            self.agent = None
            self._refresh_status()
            self._log(f"[green]permission → {escape(argument)}[/]")
        elif name == "/tools":
            try:
                agent = self._ensure_agent()
            except (ProviderError, ToolError) as exc:
                self._log(f"[red]{escape(str(exc))}[/]")
                return
            for schema in agent.tools.schemas():
                function = schema["function"]
                self._log(f"[cyan]{function['name']}[/] [dim]{escape(function['description'])}[/]")
        else:
            self._log(f"[red]unknown command: {escape(name)}[/]")

    def action_clear_log(self) -> None:
        self.query_one("#log", RichLog).clear()
