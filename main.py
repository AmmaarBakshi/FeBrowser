#!/usr/bin/env python3
"""
TermBrowser - A modular terminal-based web browser.
Entry point: wires together all modules and starts the UI.
"""

import sys
from ui.browser_ui import BrowserUI
from core.session import BrowserSession


def main():
    session = BrowserSession()
    ui = BrowserUI(session)
    try:
        ui.run()
    except KeyboardInterrupt:
        print("\n[TermBrowser] Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
