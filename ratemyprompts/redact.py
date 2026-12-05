"""Redact secrets and personal details from text before it goes into a report."""
from __future__ import annotations

import re
from pathlib import Path

from .metrics import SECRET

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"\+?\d[\d ()-]{9,}\d")
_TOKENISH = re.compile(r"\b[A-Za-z0-9_-]{32,}\b")


def redact(text: str, max_chars: int = 220) -> str:
    text = SECRET.sub("[SECRET]", text)
    text = _EMAIL.sub("[EMAIL]", text)
    text = _PHONE.sub("[PHONE]", text)
    text = _TOKENISH.sub("[TOKEN]", text)
    home = str(Path.home())
    text = text.replace(home, "~")
    text = re.sub(r"/home/[^/\s]+", "~", text)
    text = " ".join(text.split())
    return text if len(text) <= max_chars else text[: max_chars - 1] + "…"
