"""
core/fetcher.py
---------------
Responsible for all HTTP/HTTPS network requests.
Completely decoupled from rendering or UI — just returns raw responses.
"""

import requests
from dataclasses import dataclass
from typing import Optional


@dataclass
class FetchResult:
    """Holds the result of a fetch operation."""
    url: str
    status_code: int
    content_type: str
    text: str
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None and 200 <= self.status_code < 400


DEFAULT_HEADERS = {
    "User-Agent": (
        "TermBrowser/1.0 (terminal; python-requests) "
        "like Lynx/2.8.9 libwww-FM/2.14"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}


class Fetcher:
    """
    Handles HTTP fetching.
    - Follows redirects automatically.
    - Times out after `timeout` seconds.
    - Returns a FetchResult regardless of success/failure.
    """

    def __init__(self, timeout: int = 10):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def fetch(self, url: str) -> FetchResult:
        """Fetch a URL and return a FetchResult."""
        # Auto-prepend scheme if missing
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        try:
            resp = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            content_type = resp.headers.get("Content-Type", "text/html")
            return FetchResult(
                url=resp.url,
                status_code=resp.status_code,
                content_type=content_type,
                text=resp.text,
            )
        except requests.exceptions.ConnectionError as e:
            return FetchResult(url=url, status_code=0, content_type="", text="", error=f"Connection error: {e}")
        except requests.exceptions.Timeout:
            return FetchResult(url=url, status_code=0, content_type="", text="", error="Request timed out")
        except requests.exceptions.RequestException as e:
            return FetchResult(url=url, status_code=0, content_type="", text="", error=str(e))

    def close(self):
        self.session.close()
