"""Lista revisable de cuentas que no te siguen, con casillas, búsqueda y lista blanca."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Iterable, List

CHECKED, UNCHECKED = "☑", "☐"


class CandidatesPanel(ttk.Frame):
    def __init__(self, parent, *, on_unfollow: Callable[[], None],
                 on_protect: Callable[[List[str]], None]) -> None:
        super().__init__(parent, style="Main.TFrame", padding=(0, 10, 0, 0))
        self._users: List[str] = []
        self._checked: set = set()
        self._enabled = True
        self._on_unfollow = on_unfollow
        self._on_protect = on_protect
        self._filter = tk.StringVar()
        self._filter.trace_add("write", lambda *_: self._render())

        bar = ttk.Frame(self, style="Main.TFrame")
        bar.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(bar, text="Buscar:", style="Subtitle.TLabel").pack(side=tk.LEFT)
        ttk.Entry(bar, textvariable=self._filter, width=26).pack(side=tk.LEFT, padx=(6, 0))
        ttk.Button(bar, text="Ninguno", style="Secondary.TButton", command=self.select_none).pack(side=tk.RIGHT)
        ttk.Button(bar, text="Todos", style="Secondary.TButton", command=self.select_all).pack(
            side=tk.RIGHT, padx=(0, 6))

        frame = ttk.Frame(self, style="Main.TFrame")
        frame.pack(fill=tk.BOTH, expand=True)
        self._tree = ttk.Treeview(frame, columns=("sel", "user"), show="headings", selectmode="browse")
        self._tree.heading("sel", text="")
        self._tree.heading("user", text="Cuenta que sigues y no te sigue de vuelta", anchor=tk.W)
        self._tree.column("sel", width=44, stretch=False, anchor=tk.CENTER)
        self._tree.column("user", anchor=tk.W)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._tree.bind("<Button-1>", self._on_click)
        self._tree.bind("<space>", self._on_space)

        foot = ttk.Frame(self, style="Main.TFrame")
        foot.pack(fill=tk.X, pady=(10, 0))
        self._count = ttk.Label(foot, text="Sin análisis todavía.", style="Footer.TLabel")
        self._count.pack(side=tk.LEFT)
        self._btn_unfollow = ttk.Button(foot, text="Dejar de seguir (0)", style="Danger.TButton",
                                        command=on_unfollow, state=tk.DISABLED)
        self._btn_unfollow.pack(side=tk.RIGHT)
        self._btn_protect = ttk.Button(foot, text="Proteger (lista blanca)", style="Secondary.TButton",
                                       command=self._protect_checked, state=tk.DISABLED)
        self._btn_protect.pack(side=tk.RIGHT, padx=(0, 8))

    # ------------------------------------------------------------------ API
    def set_users(self, users: Iterable[str]) -> None:
        """Actualiza la lista conservando las casillas; las cuentas nuevas quedan marcadas."""
        new = set(users)
        known = set(self._users)
        self._checked = (self._checked & new) | (new - known)
        self._users = sorted(new, key=str.lower)
        self._render()

    def selected(self) -> List[str]:
        return [u for u in self._users if u in self._checked]

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._refresh_footer()

    def select_all(self) -> None:
        self._checked |= set(self._visible())
        self._render()

    def select_none(self) -> None:
        self._checked -= set(self._visible())
        self._render()

    # ------------------------------------------------------------------ interno
    def _visible(self) -> List[str]:
        term = self._filter.get().strip().lower().lstrip("@")
        return [u for u in self._users if term in u.lower()] if term else list(self._users)

    def _render(self) -> None:
        self._tree.delete(*self._tree.get_children())
        for user in self._visible():
            mark = CHECKED if user in self._checked else UNCHECKED
            self._tree.insert("", tk.END, iid=user, values=(mark, f"@{user}"))
        self._refresh_footer()

    def _toggle(self, user: str) -> None:
        if user in self._checked:
            self._checked.discard(user)
        else:
            self._checked.add(user)
        self._tree.set(user, "sel", CHECKED if user in self._checked else UNCHECKED)
        self._refresh_footer()

    def _on_click(self, event) -> None:
        if self._tree.identify_region(event.x, event.y) != "cell":
            return
        row = self._tree.identify_row(event.y)
        if row:
            self._toggle(row)

    def _on_space(self, _event) -> None:
        for row in self._tree.selection():
            self._toggle(row)

    def _protect_checked(self) -> None:
        users = self.selected()
        if users:
            self._on_protect(users)

    def _refresh_footer(self) -> None:
        n = len(self.selected())
        if self._users:
            self._count.configure(text=f"{n} de {len(self._users)} seleccionadas")
        self._btn_unfollow.configure(text=f"Dejar de seguir ({n})")
        state = tk.NORMAL if (self._enabled and n > 0) else tk.DISABLED
        self._btn_unfollow.configure(state=state)
        self._btn_protect.configure(state=state)
