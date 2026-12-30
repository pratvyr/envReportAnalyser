"""Ingestion: paste text or read files, split into individual reports.

Reports in a file are separated by a line of --- or === (3+ chars).
Malformed bytes are replaced, not fatal; empty chunks are dropped.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

log = logging.getLogger(__name__)
_SEPARATOR = re.compile(r"^\s*(?:-{3,}|={3,})\s*$", re.M)


def split_reports(text: str) -> list:
    if not text:
        return []
    parts = _SEPARATOR.split(text)
    return [p.strip() for p in parts if p and p.strip()]


def read_file(path) -> str:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"no such file: {p}")
    raw = p.read_bytes()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        log.warning("%s is not clean UTF-8; decoding with replacement", p)
        return raw.decode("utf-8", errors="replace")
