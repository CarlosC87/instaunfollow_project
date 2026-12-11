"""Lista blanca persistente: cuentas que nunca se deben dejar de seguir."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List


class Whitelist:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._items: set = set()
        self._load()

    def _load(self) -> None:
        try:
            self._items = {str(u).lower() for u in json.loads(self._path.read_text("utf-8"))}
        except (OSError, ValueError):
            self._items = set()

    def _save(self) -> None:
        self._path.write_text(json.dumps(sorted(self._items), indent=2), encoding="utf-8")

    def __contains__(self, username: str) -> bool:
        return username.lower() in self._items

    def all(self) -> List[str]:
        return sorted(self._items)

    def add(self, usernames: Iterable[str]) -> None:
        self._items |= {u.lower() for u in usernames}
        self._save()

    def remove(self, usernames: Iterable[str]) -> None:
        self._items -= {u.lower() for u in usernames}
        self._save()
