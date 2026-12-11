"""Historial CSV de cuentas dejadas de seguir (queda un registro auditable)."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path


class History:
    def __init__(self, path: Path) -> None:
        self._path = path

    def record(self, account: str, username: str) -> None:
        new_file = not self._path.exists()
        with self._path.open("a", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if new_file:
                writer.writerow(["fecha", "cuenta", "dejado_de_seguir"])
            writer.writerow([datetime.now().isoformat(timespec="seconds"), account, username])
