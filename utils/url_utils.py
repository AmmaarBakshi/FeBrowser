"""
utils/url_utils.py
-------------------
URL validation, normalization, and search-query helpers.
Pure utility — no side effects, no state.
"""

from urllib.parse import urlparse, quote_plus
import re


SEARCH_ENGINE = "https://html.duckduckgo.com/html/?q="


def normalize_url(raw: str) -> str:
    """
    Turn user input into a usable URL.
    - Bare domains (example.com) → https://example.com
    - Search terms    → DuckDuckGo HTML search URL
    - Already valid   → returned as-is
    """
    raw = raw.strip()
    if not raw:
        return ""

    # Already has a scheme
    if raw.startswith(("http://", "https://", "file://")):
        return raw

    # Looks like a domain (has a dot, no spaces)
    if re.match(r"^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z]{2,})+(/.*)?$", raw):
        return "https://" + raw

    # Treat as a search query
    return SEARCH_ENGINE + quote_plus(raw)


def is_valid_url(url: str) -> bool:
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def pretty_url(url: str, max_len: int = 80) -> str:
    """Shorten a URL for display."""
    if len(url) <= max_len:
        return url
    return url[: max_len - 3] + "..."
