"""Gestión de la lista blanca."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterable, List


class WhitelistPanel(ttk.Frame):
    def __init__(self, parent, *, on_remove: Callable[[List[str]], None]) -> None:
        super().__init__(parent, style="Main.TFrame", padding=(0, 10, 0, 0))
        self._on_remove = on_remove
        ttk.Label(self, text="Estas cuentas nunca se proponen para dejar de seguir.",
                  style="Subtitle.TLabel").pack(anchor=tk.W, pady=(0, 8))
        frame = ttk.Frame(self, style="Main.TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        self._tree = ttk.Treeview(frame, columns=("user",), show="headings", selectmode="extended")
        self._tree.heading("user", text="Lista blanca", anchor=tk.W)
        self._tree.column("user", anchor=tk.W)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        ttk.Button(self, text="Quitar de la lista blanca", style="Secondary.TButton",
                   command=self._remove).pack(anchor=tk.E, pady=(10, 0))

    def refresh(self, users: Iterable[str]) -> None:
        self._tree.delete(*self._tree.get_children())
        for user in users:
            self._tree.insert("", tk.END, iid=user, values=(f"@{user}",))

    def _remove(self) -> None:
        selected = list(self._tree.selection())
        if selected:
            self._on_remove(selected)
