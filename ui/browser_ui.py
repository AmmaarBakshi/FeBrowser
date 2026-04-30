"""
ui/browser_ui.py
-----------------
The main REPL (Read-Eval-Print Loop) for TermBrowser.
Wires together: Session ↔ Fetcher ↔ Parser ↔ Renderer.

This is the ONLY module that knows about all the others.
Each sub-module stays ignorant of the rest.
"""

import sys
from rich.console import Console
from rich.prompt import Prompt
from rich.rule import Rule
from rich import print as rprint

from core.session import BrowserSession, PageState
from core.fetcher import Fetcher
from core.parser import HTMLParser
from renderer.text_renderer import TextRenderer
from utils.url_utils import normalize_url, pretty_url
from utils.command_parser import parse_command, HELP_TEXT
from utils.logger import log, info, error as log_error

BANNER = """
[bold cyan]  ███████╗███████╗[/]
[bold cyan]  ██╔════╝██╔════╝[/]
[bold cyan]  █████╗  █████╗  [/]
[bold cyan]  ██╔══╝  ██╔══╝  [/]
[bold cyan]  ██║     ███████╗[/]
[bold cyan]  ╚═╝     ╚══════╝[/]
[dim]         BROWSER[/]  [bright_black]v1.0 · terminal edition[/]

  [dim]Type a URL, search term, or [bold]help[/bold] to get started.[/]
"""


class BrowserUI:
    """
    Interactive REPL for TermBrowser.

    Responsibilities:
      - Read user input (prompt)
      - Dispatch to the right handler
      - Coordinate Session / Fetcher / Parser / Renderer

    Each command maps 1:1 to a private _handle_* method.
    """

    def __init__(self, session: BrowserSession):
        self.session = session
        self.console = Console()
        self.fetcher = Fetcher(timeout=12)
        self.parser = HTMLParser()
        self.renderer = TextRenderer(console=self.console)
        self._show_links = True          # toggleable
        self._last_links = []            # cached links for follow
        self._running = False

    # ── Entry point ────────────────────────────────────────────────────────────

    def run(self):
        self._running = True
        self.console.clear()
        self.console.print(BANNER)
        info("ui", "TermBrowser started")

        while self._running:
            try:
                prompt_text = self._build_prompt()
                raw = Prompt.ask(f"\n[bold green]▶[/] [dim]{prompt_text}[/]\n[bold green]›[/]")
            except (EOFError, KeyboardInterrupt):
                self._handle_quit()
                break

            cmd = parse_command(raw)
            log("ui", f"Command: action={cmd.action!r} arg={cmd.argument!r}")
            self._dispatch(cmd)

    # ── Dispatch ───────────────────────────────────────────────────────────────

    def _dispatch(self, cmd):
        handlers = {
            "go":        self._handle_go,
            "back":      self._handle_back,
            "forward":   self._handle_forward,
            "reload":    self._handle_reload,
            "links":     self._handle_toggle_links,
            "follow":    self._handle_follow,
            "bookmark":  self._handle_bookmark,
            "bookmarks": self._handle_bookmarks,
            "history":   self._handle_history,
            "source":    self._handle_source,
            "help":      self._handle_help,
            "quit":      self._handle_quit,
            "exit":      self._handle_quit,
            "q":         self._handle_quit,
            "noop":      lambda _: None,
        }
        handler = handlers.get(cmd.action, self._handle_unknown)
        handler(cmd)

    # ── Handlers ───────────────────────────────────────────────────────────────

    def _handle_go(self, cmd):
        raw_target = cmd.argument or ""
        if not raw_target:
            self.renderer.render_error("Please provide a URL or search query.")
            return

        url = normalize_url(raw_target)
        self.console.print(f"\n[dim]  Fetching[/] [green]{url}[/] …")
        info("ui", f"Fetching {url}")

        result = self.fetcher.fetch(url)
        log("ui", f"Response: status={result.status_code} ok={result.ok}")

        if not result.ok:
            log_error("ui", f"Fetch failed: {result.error}")
            self.renderer.render_error(result.error or f"HTTP {result.status_code}", url=url)
            return

        parsed = self.parser.parse(result.text, base_url=result.url)
        info("ui", f"Parsed page: title={parsed.title!r} links={len(parsed.links)}")

        page = PageState(url=result.url, title=parsed.title, content=parsed.text_content)
        self.session.push(page)
        self._last_links = parsed.links

        self.renderer.render_page(parsed, show_links=self._show_links)
        self.renderer.render_status(
            f"[{result.status_code}] {pretty_url(result.url, 70)}", ok=True
        )

    def _handle_back(self, cmd):
        page = self.session.go_back()
        if not page:
            self.renderer.render_error("No previous page in history.")
            return
        self.console.print(f"\n[dim]  ◀  Back →[/] [green]{page.url}[/]")
        self._redisplay_current()

    def _handle_forward(self, cmd):
        page = self.session.go_forward()
        if not page:
            self.renderer.render_error("No forward page in history.")
            return
        self.console.print(f"\n[dim]  ▶  Forward →[/] [green]{page.url}[/]")
        self._redisplay_current()

    def _handle_reload(self, cmd):
        if not self.session.current:
            self.renderer.render_error("Nothing to reload.")
            return
        url = self.session.current.url
        self.console.print(f"\n[dim]  ↻  Reloading[/] [green]{url}[/]")
        # Pop current so push() works cleanly
        self.session._history.append(self.session.current)
        self.session.current = None
        fake_cmd = type(cmd)(action="go", argument=url, raw=url)
        self._handle_go(fake_cmd)

    def _handle_toggle_links(self, cmd):
        self._show_links = not self._show_links
        state = "ON" if self._show_links else "OFF"
        self.renderer.render_status(f"Link list toggled {state}.", ok=True)

    def _handle_follow(self, cmd):
        if not cmd.argument or not cmd.argument.isdigit():
            self.renderer.render_error("Usage: follow <link number>")
            return
        idx = int(cmd.argument) - 1
        if idx < 0 or idx >= len(self._last_links):
            self.renderer.render_error(
                f"Link {cmd.argument} is out of range (1–{len(self._last_links)})."
            )
            return
        _, url = self._last_links[idx]
        fake_cmd = type(cmd)(action="go", argument=url, raw=url)
        self._handle_go(fake_cmd)

    def _handle_bookmark(self, cmd):
        if not self.session.current:
            self.renderer.render_error("No page loaded.")
            return
        p = self.session.current
        if self.session.is_bookmarked(p.url):
            self.session.remove_bookmark(p.url)
            self.renderer.render_status(f"Bookmark removed: {p.title}", ok=True)
        else:
            self.session.add_bookmark(p.title, p.url)
            self.renderer.render_status(f"Bookmarked: {p.title}", ok=True)

    def _handle_bookmarks(self, cmd):
        self.renderer.render_bookmark_list(self.session.bookmarks)

    def _handle_history(self, cmd):
        self.renderer.render_history_list(self.session.get_history_list())

    def _handle_source(self, cmd):
        if not self.session.current:
            self.renderer.render_error("No page loaded.")
            return
        # Reparse to get raw html (stored in ParsedPage, not PageState)
        self.console.print("\n[dim]--- RAW HTML SOURCE (first 200 lines) ---[/]")
        lines = self.session.current.content.splitlines()
        for i, line in enumerate(lines[:200], 1):
            self.console.print(f"[bright_black]{i:>4}[/]  {line}")
        self.console.print("[dim]--- END ---[/]")

    def _handle_help(self, cmd):
        self.console.print(HELP_TEXT)

    def _handle_quit(self, cmd=None):
        self.console.print("\n[bold cyan]  TermBrowser closed. Goodbye![/]\n")
        self.fetcher.close()
        self._running = False
        sys.exit(0)

    def _handle_unknown(self, cmd):
        self.renderer.render_error(
            f"Unknown command: [bold]{cmd.raw}[/]\nType [bold]help[/] for a list of commands."
        )

    # ── Helpers ────────────────────────────────────────────────────────────────

    def _build_prompt(self) -> str:
        """Build the status line shown above the input prompt."""
        parts = []
        if self.session.current:
            t = self.session.current.title[:40]
            u = pretty_url(self.session.current.url, 60)
            bm = "★ " if self.session.is_bookmarked(self.session.current.url) else ""
            parts.append(f"{bm}{t}  |  {u}")
        else:
            parts.append("No page loaded")

        nav = []
        if self.session.can_go_back():    nav.append("◀ back")
        if self.session.can_go_forward(): nav.append("forward ▶")
        if nav:
            parts.append("  ".join(nav))

        return "   ·   ".join(parts)

    def _redisplay_current(self):
        """Re-render the current page from session cache (no network)."""
        page = self.session.current
        if not page:
            return
        # Re-parse from cached content
        from core.parser import ParsedPage
        fake_parsed = ParsedPage(
            title=page.title,
            text_content=page.content,
            links=self._last_links,
            raw_html="",
        )
        self.renderer.render_page(fake_parsed, show_links=self._show_links)
