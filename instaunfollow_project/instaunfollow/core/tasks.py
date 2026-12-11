"""Orquestación: ejecuta las tareas largas en un hilo y reporta con eventos.

No importa Tk. La UI solo llama a estos métodos y lee la cola de eventos.
"""
from __future__ import annotations

import logging
import queue
import random
import threading
from typing import Callable, List, Optional

from instaunfollow.config.settings import Settings
from instaunfollow.core import events as ev
from instaunfollow.core.analyzer import find_non_followers, is_incomplete
from instaunfollow.core.models import AnalysisResult, UnfollowStatus
from instaunfollow.infra.browser import BrowserError, BrowserSession
from instaunfollow.infra.instagram import InstagramClient
from instaunfollow.storage.history import History

logger = logging.getLogger(__name__)

_LIST_LABELS = {"following": "SEGUIDOS", "followers": "SEGUIDORES"}


class TaskRunner:
    def __init__(self, settings: Settings, history: History, events: "queue.Queue") -> None:
        self._settings = settings
        self._history = history
        self.events = events
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------------ API pública
    @property
    def busy(self) -> bool:
        return self._thread is not None

    def stop(self) -> None:
        self._stop.set()
        self._status("Deteniendo...", "warn")
        self._log("Se solicitó detener el proceso.", "warn")

    def detect_account(self) -> bool:
        return self._launch(lambda c: self._detect(c))

    def analyze(self, account: str) -> bool:
        return self._launch(lambda c: self._analyze(c, account))

    def unfollow(self, account: str, usernames: List[str]) -> bool:
        return self._launch(lambda c: self._unfollow(c, account, list(usernames)))

    # ------------------------------------------------------------------ infraestructura
    def _log(self, message: str, level: str = "info") -> None:
        self.events.put(ev.LogEvent(message, level))

    def _status(self, text: str, level: str = "info") -> None:
        self.events.put(ev.StatusEvent(text, level))

    def _launch(self, work: Callable[[InstagramClient], None]) -> bool:
        if self.busy:
            return False
        self._stop.clear()

        def runner() -> None:
            try:
                with BrowserSession(self._settings.cdp_url) as session:
                    work(InstagramClient(session.page, self._settings, self._stop, self._log))
            except BrowserError as exc:
                self._log(str(exc), "error")
                self.events.put(ev.AccountEvent(None, "Sin conexión con Chrome."))
            except Exception as exc:  # noqa: BLE001 - última red de seguridad del hilo
                logger.exception("Fallo inesperado en tarea")
                self._log(f"Error inesperado: {exc}", "error")
                self._status("Ocurrió un error. Revisa el registro.", "error")
            finally:
                self._thread = None
                self.events.put(ev.FinishedEvent())

        self._thread = threading.Thread(target=runner, daemon=True)
        self._thread.start()
        return True

    # ------------------------------------------------------------------ tareas
    def _detect(self, client: InstagramClient) -> None:
        self._status("Detectando cuenta activa en Chrome...", "muted")
        username = client.detect_username()
        if username:
            self._log(f"Cuenta detectada: @{username}", "success")
            self.events.put(ev.AccountEvent(username, f"Cuenta @{username} lista para analizar."))
        else:
            self._log("No se detectó sesión activa en Chrome.", "warn")
            self.events.put(ev.AccountEvent(None, "Inicia sesión en Chrome y pulsa «Actualizar»."))

    def _progress(self, kind: str, current: int, expected: Optional[int]) -> None:
        name = _LIST_LABELS.get(kind, kind.upper())
        self.events.put(ev.ProgressEvent(kind, current, expected, f"CARGANDO {name}"))
        suffix = f" / ~{expected}" if expected else ""
        self._status(f"Leyendo {name.lower()} ({current}{suffix})...", "info")

    def _analyze(self, client: InstagramClient, account: str) -> None:
        self._log(f"--- Analizando @{account} ---", "info")
        following = client.fetch_list(account, "following", self._progress)
        if self._stop.is_set():
            self._status("Análisis detenido.", "warn")
            return
        followers = client.fetch_list(account, "followers", self._progress)
        if self._stop.is_set():
            self._status("Análisis detenido.", "warn")
            return

        non_followers = find_non_followers(following.usernames, followers.usernames)
        result = AnalysisResult(
            account=account,
            following=len(following.usernames),
            followers=len(followers.usernames),
            following_expected=following.expected,
            followers_expected=followers.expected,
            non_followers=tuple(non_followers),
            followers_incomplete=is_incomplete(
                len(followers.usernames), followers.expected, self._settings.incomplete_threshold
            ),
        )
        self._log(
            f"Siguiendo {result.following} · Seguidores {result.followers} · "
            f"No te siguen {len(non_followers)}",
            "success",
        )
        self.events.put(ev.AnalysisEvent(result))

    def _unfollow(self, client: InstagramClient, account: str, usernames: List[str]) -> None:
        cap = self._settings.max_unfollows_per_run
        batch, overflow = usernames[:cap], usernames[cap:]
        total = len(batch)
        done: List[str] = []
        failed: List[str] = []
        remaining: List[str] = []
        reason = "completed"

        self._log(f"--- Dejando de seguir a {total} cuentas ---", "info")
        for idx, user in enumerate(batch, start=1):
            if self._stop.is_set():
                remaining, reason = batch[idx - 1:], "stopped"
                break

            self._status(f"({idx}/{total}) dejando de seguir a @{user}...", "info")
            status = client.unfollow(user)

            if status is UnfollowStatus.OK:
                done.append(user)
                self._history.record(account, user)
                self._log(f"[{idx}/{total}] Dejaste de seguir a @{user}", "success")
            elif status is UnfollowStatus.RATE_LIMIT:
                remaining, reason = batch[idx - 1:], "rate_limit"
                self._log(f"Instagram limitó la acción al intentar con @{user}.", "warn")
                break
            else:
                failed.append(user)
                self._log(f"[{idx}/{total}] No se pudo con @{user}.", "error")

            self.events.put(ev.ProgressEvent("unfollow", idx, total, "PROGRESO DE UNFOLLOWS"))

            if idx < total and client.sleep(random.uniform(self._settings.delay_min, self._settings.delay_max)):
                remaining, reason = batch[idx:], "stopped"
                break

        if reason == "completed" and overflow:
            reason = "cap"
        remaining = remaining + overflow
        self.events.put(ev.UnfollowEvent(done, failed, remaining, reason))
