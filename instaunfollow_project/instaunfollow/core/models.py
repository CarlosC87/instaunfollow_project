"""Modelos de dominio: datos puros, sin Tk ni Playwright."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import FrozenSet, Optional, Tuple


class UnfollowStatus(str, Enum):
    OK = "ok"
    RATE_LIMIT = "rate_limit"
    ERROR = "error"


@dataclass(frozen=True)
class FetchedList:
    usernames: FrozenSet[str]
    expected: Optional[int] = None


@dataclass(frozen=True)
class AnalysisResult:
    account: str
    following: int
    followers: int
    following_expected: Optional[int]
    followers_expected: Optional[int]
    non_followers: Tuple[str, ...]
    followers_incomplete: bool
