"""
renderer/text_renderer.py
--------------------------
Takes a ParsedPage and renders it as Rich-formatted terminal output.
Handles:
  - Word-wrapping to terminal width
  - Heading styles
  - Link list display
  - Status/error messages

No network, no parsing — just display logic.
"""

from rich.console import Console
from rich.text import Text
from rich.panel import Panel
from rich.columns import Columns
from rich.rule import Rule
from rich.style import Style
from rich import box
from rich.table import Table
from rich.padding import Padding
from typing import List, Tuple
import shutil

from core.parser import ParsedPage


# ── Colour palette ────────────────────────────────────────────────────────────
STYLE_HEADING1   = Style(color="bright_cyan",   bold=True)
STYLE_HEADING2   = Style(color="cyan",           bold=True)
STYLE_HEADING3   = Style(color="bright_blue",    bold=True)
STYLE_BODY       = Style(color="white")
STYLE_LINK       = Style(color="green",          underline=True)
STYLE_LINK_NUM   = Style(color="bright_black")
STYLE_STATUS_OK  = Style(color="bright_green")
STYLE_STATUS_ERR = Style(color="bright_red",     bold=True)
STYLE_URL_BAR    = Style(color="bright_yellow")
STYLE_BULLET     = Style(color="bright_magenta")


class TextRenderer:
    """
    Renders a ParsedPage to the terminal using Rich.
    Each method is a standalone concern — easy to override.
    """

    def __init__(self, console: Console = None):
        self.console = console or Console()

    @property
    def width(self) -> int:
        return self.console.width or shutil.get_terminal_size((80, 24)).columns

    # ── Public API ─────────────────────────────────────────────────────────────

    def render_page(self, page: ParsedPage, show_links: bool = True):
        """Full page render: header bar + body + link list."""
        self._render_title_bar(page.title)
        self._render_body(page.text_content)
        if show_links and page.links:
            self._render_link_list(page.links)

    def render_error(self, message: str, url: str = ""):
        self.console.print()
        self.console.print(Panel(
            f"[bold red]✖  Error[/]\n\n{message}" + (f"\n\n[dim]URL: {url}[/]" if url else ""),
            border_style="red",
            title="[bold red]TermBrowser Error[/]",
            padding=(1, 2),
        ))

    def render_status(self, message: str, ok: bool = True):
        style = STYLE_STATUS_OK if ok else STYLE_STATUS_ERR
        icon = "✔" if ok else "✖"
        self.console.print(f" {icon} {message}", style=style)

    def render_bookmark_list(self, bookmarks: List[Tuple[str, str]]):
        if not bookmarks:
            self.console.print("[dim]No bookmarks yet. Press 'b' on any page to bookmark it.[/]")
            return
        self.console.print(Rule("[bold cyan]Bookmarks[/]", style="cyan"))
        for i, (title, url) in enumerate(bookmarks, 1):
            self.console.print(
                f" [bright_black]{i:>2}.[/]  [bold]{title}[/]\n"
                f"       [green underline]{url}[/]"
            )

    def render_history_list(self, history):
        if not history:
            self.console.print("[dim]History is empty.[/]")
            return
        self.console.print(Rule("[bold cyan]History[/]", style="cyan"))
        for i, page in enumerate(reversed(history), 1):
            self.console.print(
                f" [bright_black]{i:>2}.[/]  [bold]{page.title}[/]\n"
                f"       [green underline]{page.url}[/]"
            )

    # ── Private rendering helpers ───────────────────────────────────────────────

    def _render_title_bar(self, title: str):
        self.console.print()
        self.console.print(Rule(f"[bold cyan]{title}[/]", style="bright_black"))

    def _render_body(self, text_content: str):
        """Parse and render the plain-text body with styling."""
        self.console.print()
        for line in text_content.splitlines():
            self._render_line(line)
        self.console.print()

    def _render_line(self, line: str):
        stripped = line.strip()

        # Heading detection (our parser prefixes with #)
        if stripped.startswith("### "):
            self.console.print(Text(stripped[4:], style=STYLE_HEADING3))
        elif stripped.startswith("## "):
            self.console.print(Text(stripped[3:], style=STYLE_HEADING2))
        elif stripped.startswith("# "):
            self.console.print(Text(stripped[2:], style=STYLE_HEADING1))

        # Horizontal rule
        elif stripped.startswith("─" * 10):
            self.console.print(Rule(style="bright_black"))

        # Bullet points
        elif stripped.startswith("•"):
            bullet = Text("  • ", style=STYLE_BULLET)
            rest = Text(stripped[2:], style=STYLE_BODY)
            self.console.print(bullet + rest)

        # Empty line
        elif not stripped:
            self.console.print()

        # Normal paragraph text
        else:
            self.console.print(Text(line, style=STYLE_BODY, overflow="fold"))

    def _render_link_list(self, links: List[Tuple[str, str]]):
        self.console.print(Rule("[dim]Links[/]", style="bright_black"))
        for i, (label, url) in enumerate(links[:30], 1):  # cap at 30
            num = Text(f"[{i:>2}] ", style=STYLE_LINK_NUM)
            lbl = Text(f"{label[:50]:<50} ", style=STYLE_BODY)
            link = Text(url[:60], style=STYLE_LINK)
            self.console.print(num + lbl + link)
        if len(links) > 30:
            self.console.print(f"[dim]  … and {len(links) - 30} more links.[/]")
        self.console.print()
