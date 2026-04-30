"""
core/parser.py
--------------
Parses raw HTML into structured data:
  - page title
  - plain-text content (for rendering)
  - extracted links (href + label)

Uses BeautifulSoup for DOM parsing.
Zero UI or network code.
"""

from dataclasses import dataclass, field
from typing import List, Tuple
from bs4 import BeautifulSoup
from urllib.parse import urljoin


@dataclass
class ParsedPage:
    """Structured output from parsing an HTML page."""
    title: str
    text_content: str
    links: List[Tuple[str, str]]  # (label, absolute_url)
    raw_html: str


class HTMLParser:
    """
    Converts raw HTML text into a ParsedPage.
    Responsibilities:
      - Extract <title>
      - Strip scripts/styles and pull text blocks
      - Collect all <a href> links with their visible text
    """

    # Tags whose entire subtree we discard
    SKIP_TAGS = {"script", "style", "noscript", "head", "meta", "link",
                 "svg", "img", "input", "button", "form", "iframe"}

    # Block-level tags that get a newline after them
    BLOCK_TAGS = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6",
                  "li", "tr", "br", "hr", "article", "section",
                  "header", "footer", "nav", "main", "aside",
                  "blockquote", "pre", "code", "table", "thead", "tbody"}

    def parse(self, html: str, base_url: str = "") -> ParsedPage:
        soup = BeautifulSoup(html, "lxml")

        title = self._extract_title(soup)
        text_content = self._extract_text(soup)
        links = self._extract_links(soup, base_url)

        return ParsedPage(
            title=title,
            text_content=text_content,
            links=links,
            raw_html=html,
        )

    # ── Private helpers ──────────────────────────────────────────

    def _extract_title(self, soup: BeautifulSoup) -> str:
        tag = soup.find("title")
        if tag:
            return tag.get_text(strip=True)
        # Fallback: first h1
        h1 = soup.find("h1")
        return h1.get_text(strip=True) if h1 else "Untitled"

    def _extract_text(self, soup: BeautifulSoup) -> str:
        """Walk the DOM and build readable plain text."""
        # Remove junk subtrees first
        for tag in soup.find_all(self.SKIP_TAGS):
            tag.decompose()

        lines = []
        self._walk(soup.body or soup, lines)

        # Collapse excessive blank lines
        collapsed = []
        blank_count = 0
        for line in lines:
            stripped = line.strip()
            if not stripped:
                blank_count += 1
                if blank_count <= 1:
                    collapsed.append("")
            else:
                blank_count = 0
                collapsed.append(stripped)

        return "\n".join(collapsed).strip()

    def _walk(self, node, lines: List[str]):
        from bs4 import NavigableString, Tag
        if isinstance(node, NavigableString):
            text = str(node)
            if text.strip():
                lines.append(text)
            return

        if not isinstance(node, Tag):
            return

        tag_name = node.name.lower() if node.name else ""

        # Headings get decoration
        if tag_name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag_name[1])
            prefix = "#" * level + " "
            text = node.get_text(" ", strip=True)
            if text:
                lines.append("")
                lines.append(prefix + text)
                lines.append("")
            return

        if tag_name == "hr":
            lines.append("\n" + "─" * 60 + "\n")
            return

        if tag_name == "br":
            lines.append("")
            return

        if tag_name == "li":
            text = node.get_text(" ", strip=True)
            if text:
                lines.append("  • " + text)
            return

        if tag_name == "a":
            text = node.get_text(" ", strip=True)
            if text:
                lines.append(text)
            return

        if tag_name in ("pre", "code"):
            text = node.get_text()
            if text.strip():
                lines.append("\n" + text + "\n")
            return

        # Generic block: recurse then add newline
        for child in node.children:
            self._walk(child, lines)

        if tag_name in self.BLOCK_TAGS:
            lines.append("")

    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Tuple[str, str]]:
        links = []
        seen = set()
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if not href or href.startswith(("#", "javascript:", "mailto:")):
                continue
            abs_url = urljoin(base_url, href) if base_url else href
            label = a.get_text(" ", strip=True) or abs_url
            if abs_url not in seen:
                seen.add(abs_url)
                links.append((label, abs_url))
        return links
