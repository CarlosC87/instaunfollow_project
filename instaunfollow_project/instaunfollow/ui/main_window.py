"""Ventana principal: solo compone paneles y traduce eventos en cambios de UI."""
from __future__ import annotations

import queue
import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from instaunfollow.config.settings import Settings
from instaunfollow.core import events as ev
from instaunfollow.core.models import AnalysisResult
from instaunfollow.core.tasks import TaskRunner
from instaunfollow.infra.browser import BrowserError, launch_chrome
from instaunfollow.storage.history import History
from instaunfollow.storage.whitelist import Whitelist
from instaunfollow.ui.account_panel import AccountPanel
from instaunfollow.ui.candidates_panel import CandidatesPanel
from instaunfollow.ui.log_panel import LogPanel
from instaunfollow.ui.theme import apply_theme
from instaunfollow.ui.whitelist_panel import WhitelistPanel
from instaunfollow.ui.widgets import Card, GradientBar, LabeledProgress, StatCard

_REASONS = {
    "completed": ("Proceso completado.", "success"),
    "stopped": ("Proceso detenido por ti.", "warn"),
    "rate_limit": ("Instagram limitó la acción. Espera unas horas antes de reintentar.", "error"),
    "cap": ("Se alcanzó el límite por ejecución; el resto sigue en la lista.", "warn"),
}


class MainWindow:
    def __init__(self, root: tk.Tk, settings: Settings) -> None:
        self.root = root
        self.settings = settings
        self.events: "queue.Queue" = queue.Queue()
        self.whitelist = Whitelist(settings.data_dir / "whitelist.json")
        self.runner = TaskRunner(settings, History(settings.data_dir / "history.csv"), self.events)

        self.account: Optional[str] = None
        self.analysis: Optional[AnalysisResult] = None
        self._unfollowed: set = set()

        root.title("InstaUnfollow · Gestor de Seguidos")
        root.geometry("900x760")
        root.minsize(760, 640)
        apply_theme(root)
        self._build()

        self._handlers = {
            ev.LogEvent: lambda e: self.log.append(e.message, e.level),
            ev.StatusEvent: lambda e: self.account_panel.set_status(e.text, e.level),
            ev.ProgressEvent: self._on_progress,
            ev.AccountEvent: self._on_account,
            ev.AnalysisEvent: self._on_analysis,
            ev.UnfollowEvent: self._on_unfollow_done,
            ev.FinishedEvent: lambda e: self._refresh_mode(),
        }
        root.after(100, self._poll)
        root.after(250, self.refresh_account)

    # ------------------------------------------------------------------ construcción
    def _build(self) -> None:
        GradientBar(self.root).pack(fill=tk.X)
        main = ttk.Frame(self.root, style="Main.TFrame", padding=16)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main, text="Instagram · Limpieza de Seguidos", style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(main, text="Analiza, revisa y decide a quién dejar de seguir. Tu sesión de Chrome se conserva.",
                  style="Subtitle.TLabel").pack(anchor=tk.W, pady=(2, 12))

        self.account_panel = AccountPanel(
            main, on_launch=self.open_chrome, on_refresh=self.refresh_account,
            on_analyze=self.analyze, on_stop=self.runner.stop)
        self.account_panel.pack(fill=tk.X, pady=(0, 10))

        stats = Card(main, style="Alt.TFrame", padding=10)
        stats.pack(fill=tk.X, pady=(0, 10))
        for col in range(4):
            stats.body.columnconfigure(col, weight=1)
        self.stat_following = StatCard(stats.body, "SIGUIENDO")
        self.stat_followers = StatCard(stats.body, "SEGUIDORES")
        self.stat_non = StatCard(stats.body, "NO TE SIGUEN")
        self.stat_done = StatCard(stats.body, "DEJADOS DE SEGUIR", "0")
        for col, card in enumerate((self.stat_following, self.stat_followers, self.stat_non, self.stat_done)):
            card.grid(row=0, column=col, sticky="nsew")

        bars = Card(main, padding=(12, 10))
        bars.pack(fill=tk.X, pady=(0, 10))
        self.bar_list = LabeledProgress(bars.body, "CARGA DE LISTAS", "List.Horizontal.TProgressbar")
        self.bar_list.pack(fill=tk.X, pady=(0, 10))
        self.bar_unfollow = LabeledProgress(bars.body, "PROGRESO DE UNFOLLOWS", "Unfollow.Horizontal.TProgressbar")
        self.bar_unfollow.pack(fill=tk.X)

        self.tabs = ttk.Notebook(main)
        self.tabs.pack(fill=tk.BOTH, expand=True)
        self.candidates = CandidatesPanel(self.tabs, on_unfollow=self.confirm_unfollow, on_protect=self.protect)
        self.whitelist_panel = WhitelistPanel(self.tabs, on_remove=self.unprotect)
        self.log = LogPanel(self.tabs)
        self.tabs.add(self.candidates, text="  Candidatos  ")
        self.tabs.add(self.whitelist_panel, text="  Lista blanca  ")
        self.tabs.add(self.log, text="  Registro  ")
        self.whitelist_panel.refresh(self.whitelist.all())

    # ------------------------------------------------------------------ cola de eventos
    def _poll(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                handler = self._handlers.get(type(event))
                if handler:
                    handler(event)
        except queue.Empty:
            pass
        self.root.after(100, self._poll)

    def _refresh_mode(self) -> None:
        busy = self.runner.busy
        self.account_panel.set_mode(busy=busy, has_account=self.account is not None)
        self.candidates.set_enabled(not busy)

    # ------------------------------------------------------------------ acciones de usuario
    def open_chrome(self) -> None:
        try:
            launch_chrome(self.settings)
            self.log.append("Chrome abierto. Inicia sesión en Instagram y pulsa «Actualizar».", "info")
            self.account_panel.set_status("Inicia sesión en Chrome y pulsa «Actualizar».", "info")
        except BrowserError as exc:
            messagebox.showerror("Chrome", str(exc), parent=self.root)

    def refresh_account(self) -> None:
        self.account = None
        self.account_panel.set_account("Comprobando...", True)
        if self.runner.detect_account():
            self._refresh_mode()

    def analyze(self) -> None:
        if not self.account:
            return
        self.bar_list.reset()
        self.bar_unfollow.reset()
        if self.runner.analyze(self.account):
            self._refresh_mode()

    def confirm_unfollow(self) -> None:
        users = self.candidates.selected()
        if not users or not self.account:
            return
        cap = self.settings.max_unfollows_per_run
        message = f"Se dejará de seguir a {min(len(users), cap)} cuentas."
        if len(users) > cap:
            message += f"\nLímite por ejecución: {cap}. El resto quedará pendiente."
        if self.analysis and self.analysis.followers_incomplete:
            message += ("\n\n⚠ La lista de seguidores se leyó incompleta: podrías dejar de seguir a "
                        "alguien que sí te sigue. Considera volver a analizar.")
        message += "\n\n¿Continuar?"
        if not messagebox.askyesno("Confirmar", message, icon="warning", parent=self.root):
            return
        self.bar_unfollow.reset()
        if self.runner.unfollow(self.account, users):
            self._refresh_mode()

    def protect(self, users: List[str]) -> None:
        self.whitelist.add(users)
        self.whitelist_panel.refresh(self.whitelist.all())
        self._reload_candidates()
        self.log.append(f"{len(users)} cuenta(s) añadidas a la lista blanca.", "info")

    def unprotect(self, users: List[str]) -> None:
        self.whitelist.remove(users)
        self.whitelist_panel.refresh(self.whitelist.all())
        self._reload_candidates()
        self.log.append(f"{len(users)} cuenta(s) quitadas de la lista blanca.", "info")

    # ------------------------------------------------------------------ eventos del worker
    def _reload_candidates(self) -> None:
        if not self.analysis:
            return
        users = [u for u in self.analysis.non_followers
                 if u not in self.whitelist and u.lower() not in self._unfollowed]
        self.candidates.set_users(users)
        self.stat_non.set(str(len(users)))

    def _on_progress(self, e: ev.ProgressEvent) -> None:
        if e.kind == "unfollow":
            self.bar_unfollow.update_progress(e.current, e.total, e.label)
            return
        card = self.stat_following if e.kind == "following" else self.stat_followers
        card.set(f"{e.current}/{e.total or '?'}")
        self.bar_list.update_progress(e.current, e.total, e.label)

    def _on_account(self, e: ev.AccountEvent) -> None:
        self.account = e.username
        self.account_panel.set_account(f"@{e.username}" if e.username else "Sin sesión", bool(e.username))
        self.account_panel.set_status(e.message, "success" if e.username else "error")

    def _on_analysis(self, e: ev.AnalysisEvent) -> None:
        self.analysis = r = e.result
        self._unfollowed.clear()
        self.stat_following.set(f"{r.following}/{r.following_expected or '?'}")
        self.stat_followers.set(f"{r.followers}/{r.followers_expected or '?'}")
        self._reset_done_counter()
        self._reload_candidates()
        self.bar_list.update_progress(1, 1, "LISTAS CARGADAS")
        self.tabs.select(self.candidates)
        if r.followers_incomplete:
            self.account_panel.set_status(
                "Aviso: la lista de seguidores parece incompleta. Revisa antes de continuar.", "warn")
        else:
            self.account_panel.set_status("Análisis listo. Revisa los candidatos y elige a quién dejar de seguir.",
                                          "success")

    def _reset_done_counter(self) -> None:
        self.stat_done.set("0")

    def _on_unfollow_done(self, e: ev.UnfollowEvent) -> None:
        self._unfollowed |= {u.lower() for u in e.unfollowed}
        self.stat_done.set(str(len(self._unfollowed)))
        self._reload_candidates()
        text, level = _REASONS.get(e.reason, _REASONS["completed"])
        self.account_panel.set_status(text, level)
        self.log.append(
            f"Resumen: {len(e.unfollowed)} correctos · {len(e.failed)} con error · {len(e.remaining)} pendientes.",
            level)
        for user in e.failed:
            self.log.append(f"  con error: @{user}", "error")
