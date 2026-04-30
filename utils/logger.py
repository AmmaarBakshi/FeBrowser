"""
utils/logger.py
---------------
Lightweight debug/info logger that writes to a file.
Controlled by the DEBUG environment variable.

Usage:
    from utils.logger import log
    log("fetcher", "GET https://example.com → 200")
"""

import os
import sys
from datetime import datetime

DEBUG = os.environ.get("TERMBROWSER_DEBUG", "0") == "1"
LOG_FILE = os.environ.get("TERMBROWSER_LOG", "termbrowser.log")

_fh = None


def _get_fh():
    global _fh
    if _fh is None and DEBUG:
        _fh = open(LOG_FILE, "a", buffering=1)
    return _fh


def log(module: str, message: str, level: str = "DEBUG"):
    if not DEBUG:
        return
    fh = _get_fh()
    ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    line = f"[{ts}] [{level:5}] [{module}] {message}\n"
    if fh:
        fh.write(line)
    else:
        sys.stderr.write(line)


def info(module: str, message: str):
    log(module, message, level="INFO")


def error(module: str, message: str):
    log(module, message, level="ERROR")
