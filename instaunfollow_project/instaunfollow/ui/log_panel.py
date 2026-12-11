"""Registro de actividad con colores por nivel."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from tkinter import scrolledtext

from instaunfollow.ui import theme


class LogPanel(ttk.Frame):
    def __init__(self, parent) -> None:
        super().__init__(parent, style="Main.TFrame", padding=(0, 10, 0, 0))
        self._text = scrolledtext.ScrolledText(
            self, wrap=tk.WORD, font=("Consolas", 9), bg=theme.SURFACE, fg=theme.TEXT,
            insertbackground=theme.TEXT, relief=tk.FLAT, padx=12, pady=10, state=tk.DISABLED)
        self._text.pack(fill=tk.BOTH, expand=True)
        for level, color in theme.LOG_COLORS.items():
            self._text.tag_configure(level, foreground=color)

    def append(self, message: str, level: str = "info") -> None:
        self._text.configure(state=tk.NORMAL)
        self._text.insert(tk.END, message + "\n", level if level in theme.LOG_COLORS else "info")
        self._text.see(tk.END)
        self._text.configure(state=tk.DISABLED)
