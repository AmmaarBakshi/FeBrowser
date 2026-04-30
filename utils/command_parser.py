"""
utils/command_parser.py
------------------------
Parses raw terminal input into structured Command objects.
All commands are documented here — this is the single source of truth
for what the browser understands.

Commands:
  go <url|query>     Navigate to URL or search
  back               Go back in history
  forward            Go forward in history
  reload             Reload the current page
  links              Toggle link list visibility
  follow <n>         Follow link number n
  bookmark           Bookmark the current page
  bookmarks          Show all bookmarks
  history            Show browsing history
  source             Show raw HTML source
  help               Show help
  quit / exit / q    Quit the browser
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Command:
    action: str                   # One of the recognised actions below
    argument: Optional[str] = None  # For 'go', 'follow', etc.
    raw: str = ""                 # Original input string


ACTIONS = {
    "go", "back", "forward", "reload", "links",
    "follow", "bookmark", "bookmarks", "history",
    "source", "help", "quit", "exit", "q",
}


def parse_command(raw_input: str) -> Command:
    """
    Parse a line of user input into a Command.
    Handles shortcuts and bare URL entry.
    """
    raw = raw_input.strip()
    if not raw:
        return Command(action="noop", raw=raw)

    parts = raw.split(None, 1)  # split on first whitespace only
    verb = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else None

    # Direct recognised command
    if verb in ACTIONS:
        return Command(action=verb, argument=arg, raw=raw)

    # Bare number → follow that link
    if verb.isdigit():
        return Command(action="follow", argument=verb, raw=raw)

    # Anything else → treat as a navigation target (URL or search)
    return Command(action="go", argument=raw, raw=raw)


HELP_TEXT = """
┌─────────────────────────────────────────────────────────────┐
│                     TermBrowser Commands                     │
├─────────────────────────┬───────────────────────────────────┤
│  go <url or query>      │  Navigate or search               │
│  <url or query>         │  Same as above (shortcut)         │
│  back                   │  Go back in history               │
│  forward                │  Go forward in history            │
│  reload                 │  Reload current page              │
│  <number>               │  Follow link by number            │
│  follow <n>             │  Same as above                    │
│  links                  │  Toggle link list                 │
│  bookmark               │  Bookmark current page            │
│  bookmarks              │  Show all bookmarks               │
│  history                │  Show browsing history            │
│  source                 │  Show raw HTML                    │
│  help                   │  Show this help                   │
│  quit / q / exit        │  Exit browser                     │
└─────────────────────────┴───────────────────────────────────┘
"""
