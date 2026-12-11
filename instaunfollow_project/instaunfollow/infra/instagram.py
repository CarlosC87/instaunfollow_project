"""Acciones sobre Instagram web con Playwright. No conoce Tk ni la UI."""
from __future__ import annotations

import re
import threading
import time
from typing import Callable, Optional

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeout

from instaunfollow.config.settings import Settings
from instaunfollow.core.models import FetchedList, UnfollowStatus
from instaunfollow.core.parsing import parse_count
from instaunfollow.infra import selectors as sel

LogFn = Callable[[str, str], None]
ProgressFn = Callable[[str, int, Optional[int]], None]


class InstagramClient:
    def __init__(self, page: Page, settings: Settings, stop: threading.Event, log: LogFn) -> None:
        self.page = page
        self._settings = settings
        self._stop = stop
        self._log = log

    # ------------------------------------------------------------------ utilidades
    def sleep(self, seconds: float) -> bool:
        """Pausa interrumpible. Devuelve True si se pidió detener."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self._stop.is_set():
                return True
            time.sleep(min(0.1, max(0.0, end - time.monotonic())))
        return self._stop.is_set()

    def _settle(self, seconds: float) -> None:
        self.page.wait_for_timeout(int(seconds * 1000))

    @staticmethod
    def _wait_visible(locator: Locator, timeout_ms: int = 1500) -> bool:
        # Locator.is_visible(timeout=...) ignora el timeout; wait_for sí espera de verdad.
        try:
            locator.wait_for(state="visible", timeout=timeout_ms)
            return True
        except PlaywrightTimeout:
            return False

    def _close_dialog(self) -> None:
        try:
            if self.page.locator(sel.DIALOG).first.is_visible():
                self.page.keyboard.press("Escape")
                self._settle(0.5)
        except PlaywrightError:
            pass

    def _is_blocked(self) -> bool:
        try:
            text = self.page.inner_text("body").lower()
        except PlaywrightError:
            return False
        return any(phrase in text for phrase in sel.BLOCK_PHRASES)

    # ------------------------------------------------------------------ cuenta activa
    def detect_username(self) -> Optional[str]:
        self.page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
        self._settle(1.5)
        self._close_dialog()

        for label in sel.LOGIN_LINK_LABELS:
            link = self.page.get_by_role("link", name=label, exact=True).first
            if self._wait_visible(link, 600):
                return None

        try:
            for link in self.page.locator('a[href^="/"]').all():
                href = (link.get_attribute("href") or "").strip("/")
                if href and "/" not in href and href.lower() not in sel.RESERVED_PATHS:
                    if (link.inner_text() or "").strip().lower() in sel.PROFILE_LINK_TEXTS:
                        return href
        except PlaywrightError:
            pass

        try:
            match = re.search(r'"username":"([^"]+)"', self.page.content())
            if match and match.group(1).lower() not in sel.RESERVED_PATHS:
                return match.group(1).strip()
        except PlaywrightError:
            pass
        return None

    # ------------------------------------------------------------------ listas
    def _open_list(self, username: str, kind: str) -> Optional[int]:
        for selector in (
            f'a[href="/{username}/{kind}/"]',
            f'a[href="/{username}/{kind}"]',
            f'a[href*="/{username}/{kind}"]',
        ):
            link = self.page.locator(selector).first
            if self._wait_visible(link, 1500):
                expected = parse_count(link.inner_text() or "")
                link.click()
                return expected

        for container in ("header", "main", "body"):
            for word in sel.LIST_KEYWORDS[kind]:
                try:
                    candidate = self.page.locator(container).get_by_text(
                        re.compile(rf"\b{word}\b", re.I)
                    ).first
                    if not self._wait_visible(candidate, 1500):
                        continue
                    wrapper = candidate.locator("xpath=ancestor::a[1] | ancestor::button[1]").first
                    target = wrapper if wrapper.count() > 0 else candidate
                    expected = parse_count(target.inner_text() or "")
                    target.click()
                    return expected
                except PlaywrightError:
                    continue
        raise RuntimeError(f"No se encontró el acceso a '{kind}' en el perfil de @{username}.")

    def fetch_list(self, username: str, kind: str, on_progress: Optional[ProgressFn] = None) -> FetchedList:
        self._log(f"Abriendo lista '{kind}' de @{username}...", "info")
        self.page.goto(f"https://www.instagram.com/{username}/", wait_until="domcontentloaded")
        self._settle(2.0)
        self._close_dialog()

        expected = self._open_list(username, kind)
        dialog = self.page.locator(sel.DIALOG).first
        dialog.wait_for(state="visible", timeout=15000)
        self._settle(2.2)

        found: set = set()
        ignore = {username.lower()} | sel.RESERVED_PATHS
        max_idle = 24 if (expected and expected > 500) else 14
        idle = 0
        previous = 0
        last_log_count, last_log_time = 0, time.monotonic()

        if on_progress:
            on_progress(kind, 0, expected)

        while idle < max_idle and not self._stop.is_set():
            if dialog.count() == 0 or not dialog.is_visible():
                self._log(f"El modal de '{kind}' se cerró antes de terminar.", "warn")
                break

            for href in dialog.evaluate(sel.COLLECT_HREFS_JS):
                name = (href or "").strip("/")
                if name and "/" not in name and name.lower() not in ignore:
                    found.add(name)

            current = len(found)
            if on_progress:
                on_progress(kind, current, expected)

            if current == previous:
                idle += 1
            else:
                idle, previous = 0, current
                now = time.monotonic()
                if current - last_log_count >= 25 or now - last_log_time >= 4.0 or current <= 12:
                    self._log(f"  [{kind}] cargados: {current}" + (f" / ~{expected}" if expected else ""), "muted")
                    last_log_count, last_log_time = current, now

            if expected and current >= expected and idle >= 2:
                break

            moved = dialog.evaluate(sel.SCROLL_DIALOG_JS)
            box = dialog.bounding_box()
            if box:
                self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
                self.page.mouse.wheel(0, 1400 if moved else 2800)
            if self.sleep(2.0):
                break

        self._log(f"'{kind}' leídos: {len(found)}" + (f" / ~{expected}" if expected else ""), "info")
        self.page.keyboard.press("Escape")
        self._settle(0.5)
        return FetchedList(frozenset(found), expected)

    # ------------------------------------------------------------------ unfollow
    def unfollow(self, username: str) -> UnfollowStatus:
        try:
            self.page.goto(f"https://www.instagram.com/{username}/", wait_until="domcontentloaded")
            self._settle(1.0)
            if self._is_blocked():
                return UnfollowStatus.RATE_LIMIT

            button = self._find_following_button()
            if button is None:
                return UnfollowStatus.ERROR
            button.click()
            self._settle(0.5)

            if not self._confirm_unfollow():
                return UnfollowStatus.ERROR
            self._settle(0.8)
            return UnfollowStatus.RATE_LIMIT if self._is_blocked() else UnfollowStatus.OK
        except (PlaywrightTimeout, PlaywrightError) as exc:
            self._log(f"  detalle técnico @{username}: {str(exc).splitlines()[0]}", "muted")
            return UnfollowStatus.ERROR

    def _find_following_button(self) -> Optional[Locator]:
        for label in sel.FOLLOWING_BUTTON_LABELS:
            candidate = self.page.locator("header button").filter(has_text=label).first
            if self._wait_visible(candidate, 1500):
                return candidate
        return None

    def _confirm_unfollow(self) -> bool:
        for label in sel.UNFOLLOW_CONFIRM_LABELS:
            button = self.page.get_by_role("button", name=label, exact=True).first
            if self._wait_visible(button, 1500):
                button.click()
                return True
        return False
