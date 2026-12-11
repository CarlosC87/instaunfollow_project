"""Mensajes que el hilo de trabajo envía a la interfaz (vía queue.Queue).

El hilo nunca toca widgets de Tk: solo publica eventos y la UI los consume.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from instaunfollow.core.models import AnalysisResult


@dataclass(frozen=True)
class LogEvent:
    message: str
    level: str = "info"  # info | success | warn | error | muted


@dataclass(frozen=True)
class StatusEvent:
    text: str
    level: str = "info"


@dataclass(frozen=True)
class ProgressEvent:
    kind: str  # following | followers | unfollow
    current: int
    total: Optional[int]
    label: str


@dataclass(frozen=True)
class AccountEvent:
    username: Optional[str]
    message: str


@dataclass(frozen=True)
class AnalysisEvent:
    result: AnalysisResult


@dataclass(frozen=True)
class UnfollowEvent:
    unfollowed: List[str]
    failed: List[str]
    remaining: List[str]
    reason: str  # completed | stopped | rate_limit | cap


@dataclass(frozen=True)
class FinishedEvent:
    pass
