"""Lógica de negocio pura: fácil de probar sin abrir el navegador."""
from __future__ import annotations

from typing import Iterable, List, Optional


def find_non_followers(following: Iterable[str], followers: Iterable[str]) -> List[str]:
    """Cuentas que sigues y que no te siguen (comparación sin distinguir mayúsculas)."""
    followers_lower = {u.lower() for u in followers}
    return sorted((u for u in following if u.lower() not in followers_lower), key=str.lower)


def is_incomplete(found: int, expected: Optional[int], threshold: float = 0.85) -> bool:
    """True si se leyó claramente menos de lo que indica el perfil."""
    return bool(expected) and found < int(expected * threshold)
