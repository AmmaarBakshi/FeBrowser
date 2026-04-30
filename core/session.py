"""
core/session.py
---------------
Manages browser state: history, bookmarks, current page.
Pure data layer — no network or UI code here.
"""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PageState:
    """Represents a visited page."""
    url: str
    title: str
    content: str  # rendered plain-text content


class BrowserSession:
    """
    Tracks browsing state across the session.
    - history: stack of visited PageState objects
    - bookmarks: list of (title, url) tuples
    - current: the active page
    """

    def __init__(self):
        self._history: List[PageState] = []
        self._forward_stack: List[PageState] = []
        self.bookmarks: List[tuple] = []
        self.current: Optional[PageState] = None

    # ── History ──────────────────────────────────────────────────

    def push(self, page: PageState):
        """Push a new page onto history, clearing forward stack."""
        if self.current:
            self._history.append(self.current)
        self._forward_stack.clear()
        self.current = page

    def go_back(self) -> Optional[PageState]:
        """Go back one page. Returns the page or None if at start."""
        if not self._history:
            return None
        if self.current:
            self._forward_stack.append(self.current)
        self.current = self._history.pop()
        return self.current

    def go_forward(self) -> Optional[PageState]:
        """Go forward one page. Returns the page or None."""
        if not self._forward_stack:
            return None
        if self.current:
            self._history.append(self.current)
        self.current = self._forward_stack.pop()
        return self.current

    def can_go_back(self) -> bool:
        return bool(self._history)

    def can_go_forward(self) -> bool:
        return bool(self._forward_stack)

    def get_history_list(self) -> List[PageState]:
        return list(self._history)

    # ── Bookmarks ─────────────────────────────────────────────────

    def add_bookmark(self, title: str, url: str):
        entry = (title, url)
        if entry not in self.bookmarks:
            self.bookmarks.append(entry)

    def remove_bookmark(self, url: str):
        self.bookmarks = [(t, u) for t, u in self.bookmarks if u != url]

    def is_bookmarked(self, url: str) -> bool:
        return any(u == url for _, u in self.bookmarks)
