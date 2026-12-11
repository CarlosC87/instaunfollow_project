"""Interpreta contadores de Instagram como '1.234', '12,5 mil' o '12.5K'."""
from __future__ import annotations

import re
from typing import Optional

_PATTERN = re.compile(r"(\d[\d.,]*)\s*(millones|mil|k|m)?(?![a-z])", re.IGNORECASE)
_MULT = {"k": 1_000, "mil": 1_000, "m": 1_000_000, "millones": 1_000_000}


def parse_count(text: str) -> Optional[int]:
    match = _PATTERN.search(text or "")
    if not match:
        return None
    number, suffix = match.group(1), (match.group(2) or "").lower()
    try:
        if suffix:
            return int(float(number.replace(",", ".")) * _MULT[suffix])
        return int(re.sub(r"[.,]", "", number))
    except ValueError:
        return None
