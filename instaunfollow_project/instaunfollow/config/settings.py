"""Configuración centralizada (antes eran constantes sueltas en el código).

Cualquier valor se puede sobrescribir con ~/.instaunfollow/settings.json
Ejemplo para reutilizar tu perfil de Chrome anterior en Windows:
    {"chrome_profile_dir": "C:\\\\chrome-debug", "max_unfollows_per_run": 50}
"""
from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path

APP_DIR = Path.home() / ".instaunfollow"


@dataclass
class Settings:
    cdp_port: int = 9222
    chrome_profile_dir: Path = APP_DIR / "chrome-profile"
    data_dir: Path = APP_DIR / "data"

    # Ritmo de trabajo: pausa aleatoria entre unfollows y tope por ejecución.
    delay_min: float = 5.0
    delay_max: float = 9.0
    max_unfollows_per_run: int = 100

    # Si se leyó menos de este % de los seguidores esperados, se avisa.
    incomplete_threshold: float = 0.85

    @property
    def cdp_url(self) -> str:
        return f"http://localhost:{self.cdp_port}"

    @classmethod
    def load(cls, path: Path = APP_DIR / "settings.json") -> "Settings":
        settings = cls()
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raw = {}
            for f in fields(cls):
                if f.name in raw:
                    value = raw[f.name]
                    if isinstance(getattr(settings, f.name), Path):
                        value = Path(value)
                    setattr(settings, f.name, value)
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        settings.chrome_profile_dir.mkdir(parents=True, exist_ok=True)
        return settings
