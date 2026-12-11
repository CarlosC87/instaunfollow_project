"""Widgets reutilizables."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Optional

from instaunfollow.ui import theme


class Card(tk.Frame):
    """Marco con borde fino. Los hijos se colocan en `.body`."""

    def __init__(self, parent: tk.Misc, style: str = "Card.TFrame", padding=14) -> None:
        super().__init__(parent, bg=theme.BORDER, padx=1, pady=1)
        self.body = ttk.Frame(self, style=style, padding=padding)
        self.body.pack(fill=tk.BOTH, expand=True)


class GradientBar(tk.Canvas):
    COLORS = ("#FEDA75", "#FA7E1E", "#D62976", "#962FBF", "#4F5BD5")

    def __init__(self, parent: tk.Misc, height: int = 4) -> None:
        super().__init__(parent, height=height, bg=theme.BG, highlightthickness=0, bd=0)
        self._h = height
        self.bind("<Configure>", lambda e: self._draw(e.width))

    def _draw(self, width: int) -> None:
        self.delete("grad")
        if width <= 0:
            return
        rgb = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in self.COLORS]
        segments = len(rgb) - 1
        for x in range(width):
            pos = x / max(width - 1, 1) * segments
            i = min(int(pos), segments - 1)
            f = pos - i
            r, g, b = (int(rgb[i][k] + (rgb[i + 1][k] - rgb[i][k]) * f) for k in range(3))
            self.create_line(x, 0, x, self._h, fill=f"#{r:02x}{g:02x}{b:02x}", tags="grad")


class StatCard(ttk.Frame):
    def __init__(self, parent: tk.Misc, title: str, initial: str = "-") -> None:
        super().__init__(parent, style="Alt.TFrame")
        self._value = ttk.Label(self, text=initial, style="StatNum.TLabel")
        self._value.pack()
        ttk.Label(self, text=title, style="StatLbl.TLabel").pack()

    def set(self, value: str) -> None:
        self._value.configure(text=value)


class LabeledProgress(ttk.Frame):
    def __init__(self, parent: tk.Misc, title: str, bar_style: str) -> None:
        super().__init__(parent, style="Card.TFrame")
        row = ttk.Frame(self, style="Card.TFrame")
        row.pack(fill=tk.X)
        self._title = ttk.Label(row, text=title, style="BarTitle.TLabel")
        self._title.pack(side=tk.LEFT)
        self._pct = ttk.Label(row, text="0%", style="BarPct.TLabel")
        self._pct.pack(side=tk.RIGHT)
        self._bar = ttk.Progressbar(self, style=bar_style, orient=tk.HORIZONTAL, mode="determinate", maximum=100)
        self._bar.pack(fill=tk.X, pady=(4, 0))
        self._default_title = title

    def update_progress(self, current: int, total: Optional[int], label: Optional[str] = None) -> None:
        if label:
            self._title.configure(text=label)
        if not total:
            if str(self._bar["mode"]) != "indeterminate":
                self._bar.configure(mode="indeterminate")
                self._bar.start(14)
            self._pct.configure(text=str(current))
            return
        if str(self._bar["mode"]) != "determinate":
            self._bar.stop()
            self._bar.configure(mode="determinate", maximum=100)
        pct = min(100, max(0, int(current / total * 100)))
        self._bar["value"] = pct
        self._pct.configure(text=f"{current}/{total} ({pct}%)")

    def reset(self) -> None:
        self._bar.stop()
        self._bar.configure(mode="determinate", maximum=100, value=0)
        self._title.configure(text=self._default_title)
        self._pct.configure(text="0%")
