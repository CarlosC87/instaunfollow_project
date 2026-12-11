"""Conexión con tu Chrome real (con sesión iniciada) vía CDP, y lanzador de Chrome."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from playwright.sync_api import Browser, Page, Playwright, sync_playwright

from instaunfollow.config.settings import Settings


class BrowserError(RuntimeError):
    """Problema al conectar o al encontrar una pestaña utilizable."""


class BrowserSession:
    """Context manager: abre Playwright, se conecta por CDP y entrega una página de IG.

    Debe usarse dentro del mismo hilo donde se crea (restricción de Playwright sync).
    """

    def __init__(self, cdp_url: str) -> None:
        self._cdp_url = cdp_url
        self._pw: Optional[Playwright] = None
        self._browser: Optional[Browser] = None
        self.page: Page = None  # type: ignore[assignment]

    def __enter__(self) -> "BrowserSession":
        self._pw = sync_playwright().start()
        try:
            self._browser = self._pw.chromium.connect_over_cdp(self._cdp_url)
        except Exception as exc:
            self._pw.stop()
            raise BrowserError(
                f"No se pudo conectar a Chrome en {self._cdp_url}. "
                "Usa el botón «Abrir Chrome» o lánzalo con --remote-debugging-port."
            ) from exc
        self.page = self._pick_page()
        return self

    def __exit__(self, *exc_info) -> None:
        # No cerramos el navegador: es el Chrome del usuario y su sesión debe seguir abierta.
        if self._pw:
            self._pw.stop()

    def _pick_page(self) -> Page:
        assert self._browser is not None
        for context in self._browser.contexts:
            for page in context.pages:
                if "instagram.com" in page.url:
                    return page
        if self._browser.contexts and self._browser.contexts[0].pages:
            page = self._browser.contexts[0].pages[0]
            page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            return page
        raise BrowserError("Chrome no tiene ninguna pestaña abierta.")


def find_chrome() -> Optional[str]:
    if sys.platform.startswith("win"):
        for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if base:
                exe = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
                if exe.exists():
                    return str(exe)
        return None
    if sys.platform == "darwin":
        exe = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        return str(exe) if exe.exists() else None
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def launch_chrome(settings: Settings) -> None:
    """Abre Chrome con depuración remota y un perfil propio (ahí inicias sesión una vez)."""
    exe = find_chrome()
    if not exe:
        raise BrowserError("No se encontró Google Chrome instalado.")
    subprocess.Popen(
        [
            exe,
            f"--remote-debugging-port={settings.cdp_port}",
            f"--user-data-dir={settings.chrome_profile_dir}",
            "https://www.instagram.com/",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(0.5)
