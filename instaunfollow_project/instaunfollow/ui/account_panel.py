"""Panel superior: cuenta activa, estado y botones de control."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from instaunfollow.ui import theme
from instaunfollow.ui.widgets import Card


class AccountPanel(ttk.Frame):
    def __init__(self, parent, *, on_launch: Callable, on_refresh: Callable,
                 on_analyze: Callable, on_stop: Callable) -> None:
        super().__init__(parent, style="Main.TFrame")
        body = Card(self)
        body.pack(fill=tk.X)
        body = body.body

        top = ttk.Frame(body, style="Card.TFrame")
        top.pack(fill=tk.X)
        ttk.Label(top, text="CUENTA ACTUAL:", style="Label.TLabel").pack(side=tk.LEFT)
        self._account = ttk.Label(top, text="Comprobando...", style="User.TLabel")
        self._account.pack(side=tk.LEFT, padx=(8, 0))

        self._status = ttk.Label(body, text="Conectando con Chrome...", style="Status.TLabel")
        self._status.pack(anchor=tk.W, pady=(6, 2))
        ttk.Label(body, text="Para cambiar de cuenta, hazlo en Chrome y pulsa «Actualizar».",
                  style="Muted.TLabel").pack(anchor=tk.W, pady=(0, 10))

        row = ttk.Frame(body, style="Card.TFrame")
        row.pack(fill=tk.X)
        self._btn_launch = ttk.Button(row, text="Abrir Chrome", style="Secondary.TButton", command=on_launch)
        self._btn_refresh = ttk.Button(row, text="Actualizar", style="Secondary.TButton", command=on_refresh)
        self._btn_analyze = ttk.Button(row, text="Analizar cuenta", style="Primary.TButton", command=on_analyze)
        self._btn_stop = ttk.Button(row, text="Detener", style="Danger.TButton", command=on_stop)
        self._btn_launch.pack(side=tk.LEFT, padx=(0, 8))
        self._btn_refresh.pack(side=tk.LEFT, padx=(0, 8))
        self._btn_analyze.pack(side=tk.LEFT)
        self._btn_stop.pack(side=tk.RIGHT)
        self.set_mode(busy=False, has_account=False)

    def set_account(self, text: str, ok: bool) -> None:
        self._account.configure(text=text, foreground=theme.BLUE if ok else theme.RED)

    def set_status(self, text: str, level: str = "info") -> None:
        self._status.configure(text=text, foreground=theme.LEVEL_COLORS.get(level, theme.TEXT))

    def set_mode(self, *, busy: bool, has_account: bool) -> None:
        def state(enabled: bool) -> str:
            return tk.NORMAL if enabled else tk.DISABLED

        self._btn_launch.configure(state=state(not busy))
        self._btn_refresh.configure(state=state(not busy))
        self._btn_analyze.configure(state=state(not busy and has_account))
        self._btn_stop.configure(state=state(busy))
