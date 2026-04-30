# TermBrowser 🖥️

A modular, terminal-based web browser written in Python.

---

## Project Structure

```
termbrowser/
│
├── main.py                   ← Entry point — wires everything together
│
├── core/                     ← Pure logic, zero UI
│   ├── fetcher.py            ← HTTP requests (requests library)
│   ├── parser.py             ← HTML → plain text + links (BeautifulSoup)
│   └── session.py            ← History, bookmarks, current page state
│
├── renderer/                 ← Display formatting
│   └── text_renderer.py      ← Rich-powered terminal output
│
├── ui/                       ← User interaction
│   └── browser_ui.py         ← REPL loop — reads input, dispatches commands
│
└── utils/                    ← Helpers (no side effects)
    ├── url_utils.py           ← URL normalization, search-query detection
    ├── command_parser.py      ← Turns raw input → Command objects
    └── logger.py              ← Debug file logger
```

**Module dependency rule:**
```
ui → core + renderer + utils
renderer → core
core → (nothing internal)
utils → (nothing internal)
```
Each layer only knows about the layers below it.

---

## Installation

```bash
pip install -r requirements.txt
```

Requirements: `requests`, `beautifulsoup4`, `lxml`, `rich`, `prompt_toolkit`

---

## Running

```bash
python main.py
```

---

## Commands

| Command              | Description                          |
|----------------------|--------------------------------------|
| `go <url or query>`  | Navigate to URL or search DuckDuckGo |
| `<url or query>`     | Same — bare input is auto-detected   |
| `back`               | Go back in history                   |
| `forward`            | Go forward in history                |
| `reload`             | Reload current page                  |
| `<number>`           | Follow link by number                |
| `follow <n>`         | Same as above                        |
| `links`              | Toggle link list on/off              |
| `bookmark`           | Toggle bookmark for current page     |
| `bookmarks`          | List all bookmarks                   |
| `history`            | Show browsing history                |
| `source`             | Show plain-text source of page       |
| `help`               | Show help                            |
| `quit` / `q`         | Exit                                 |

---

## How to Debug

### 1. Enable the built-in debug logger

```bash
TERMBROWSER_DEBUG=1 python main.py
```

This writes timestamped logs to `termbrowser.log`:
```
[12:34:56.789] [INFO ] [ui] TermBrowser started
[12:34:57.001] [DEBUG] [ui] Command: action='go' arg='python.org'
[12:34:57.500] [INFO ] [ui] Fetching https://python.org
[12:34:58.200] [DEBUG] [ui] Response: status=200 ok=True
```

Change log file path:
```bash
TERMBROWSER_DEBUG=1 TERMBROWSER_LOG=/tmp/tb.log python main.py
```

### 2. Test individual modules in isolation

Each module is independently importable and testable:

```python
# Test fetcher only
from core.fetcher import Fetcher
f = Fetcher()
result = f.fetch("https://example.com")
print(result.status_code, result.ok, result.text[:200])

# Test parser only
from core.parser import HTMLParser
p = HTMLParser()
parsed = p.parse("<html><title>Hi</title><body><h1>Hello</h1></body></html>")
print(parsed.title, parsed.text_content, parsed.links)

# Test URL normalization
from utils.url_utils import normalize_url
print(normalize_url("python.org"))           # → https://python.org
print(normalize_url("what is asyncio"))      # → DuckDuckGo search URL
```

### 3. Add print/log statements

In any module, add debug prints:
```python
from utils.logger import log
log("mymodule", f"Value is {some_var}")   # Only prints when DEBUG=1
```

Or use plain `print()` for quick inspection during dev.

### 4. Run with Python's built-in debugger (pdb)

```bash
python -m pdb main.py
```

Useful pdb commands:
- `n` — next line
- `s` — step into function
- `b core/fetcher.py:42` — set breakpoint
- `p result` — print variable
- `c` — continue

### 5. Check network issues

If a page won't load, test the fetcher standalone:
```python
from core.fetcher import Fetcher
r = Fetcher().fetch("https://the-failing-site.com")
print(r.error)        # None if ok
print(r.status_code)  # 0 = no connection, 4xx/5xx = server error
```

### 6. Inspect parsed output

If page text looks wrong, check the parser:
```python
from core.parser import HTMLParser
import requests
html = requests.get("https://example.com").text
parsed = HTMLParser().parse(html, "https://example.com")
print(parsed.text_content)
print(parsed.links[:5])
```

---

## Extending the Browser

| Want to add...           | Where to do it                              |
|--------------------------|---------------------------------------------|
| New command              | `utils/command_parser.py` + `ui/browser_ui.py` |
| Different search engine  | `utils/url_utils.py` → `SEARCH_ENGINE`     |
| Custom styling           | `renderer/text_renderer.py`                 |
| Cookie / auth support    | `core/fetcher.py` (add to `self.session`)  |
| Download files           | New `core/downloader.py` module            |
| Cache pages              | New `core/cache.py` module                 |
| Config file              | New `utils/config.py` module               |
