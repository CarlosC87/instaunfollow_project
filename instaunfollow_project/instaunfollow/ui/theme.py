"""Colores y estilos ttk (estética oscura tipo Instagram)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

BG = "#000000"
SURFACE = "#121212"
SURFACE_ALT = "#1C1C1C"
BORDER = "#262626"
TEXT = "#F5F5F5"
MUTED = "#A8A8A8"
BLUE = "#0095F6"
BLUE_HOVER = "#1877F2"
RED = "#ED4956"
GREEN = "#2ECC71"
AMBER = "#FFB020"

LEVEL_COLORS = {"info": BLUE, "success": GREEN, "warn": AMBER, "error": RED, "muted": MUTED}
LOG_COLORS = {"info": TEXT, "success": GREEN, "warn": AMBER, "error": RED, "muted": MUTED}
FONT = "Segoe UI"


def apply_theme(root: tk.Misc) -> None:
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")

    for name, bg in (("Main", BG), ("Card", SURFACE), ("Alt", SURFACE_ALT)):
        s.configure(f"{name}.TFrame", background=bg)

    def label(style: str, bg: str, fg: str, size: int, bold: bool = False) -> None:
        s.configure(style, background=bg, foreground=fg, font=(FONT, size, "bold" if bold else "normal"))

    label("Title.TLabel", BG, TEXT, 17, True)
    label("Subtitle.TLabel", BG, MUTED, 9)
    label("Label.TLabel", SURFACE, TEXT, 10, True)
    label("Muted.TLabel", SURFACE, MUTED, 9)
    label("User.TLabel", SURFACE, BLUE, 12, True)
    label("Status.TLabel", SURFACE, BLUE, 9, True)
    label("StatNum.TLabel", SURFACE_ALT, TEXT, 12, True)
    label("StatLbl.TLabel", SURFACE_ALT, MUTED, 8)
    label("BarTitle.TLabel", SURFACE, TEXT, 8, True)
    label("BarPct.TLabel", SURFACE, MUTED, 8, True)
    label("Footer.TLabel", BG, MUTED, 9)

    def button(style: str, bg: str, fg: str, hover: str, dis_bg: str, dis_fg: str, bold: bool) -> None:
        s.configure(style, background=bg, foreground=fg, borderwidth=0, focusthickness=0,
                    font=(FONT, 9, "bold" if bold else "normal"), padding=(12, 7))
        s.map(style, background=[("active", hover), ("disabled", dis_bg)], foreground=[("disabled", dis_fg)])

    button("Primary.TButton", BLUE, "#FFFFFF", BLUE_HOVER, "#1A3A52", "#7A8A99", True)
    button("Secondary.TButton", SURFACE_ALT, TEXT, "#2A2A2A", SURFACE, "#555555", False)
    button("Danger.TButton", "#2B1114", RED, "#42161B", SURFACE, "#6E3237", True)

    for name, color in (("List", BLUE), ("Unfollow", GREEN)):
        s.configure(f"{name}.Horizontal.TProgressbar", troughcolor=SURFACE_ALT, background=color,
                    bordercolor=BORDER, lightcolor=color, darkcolor=color, thickness=10)

    s.configure("Treeview", background=SURFACE, fieldbackground=SURFACE, foreground=TEXT,
                rowheight=26, borderwidth=0, font=(FONT, 10))
    s.map("Treeview", background=[("selected", "#16324A")], foreground=[("selected", TEXT)])
    s.configure("Treeview.Heading", background=SURFACE_ALT, foreground=MUTED,
                font=(FONT, 9, "bold"), borderwidth=0, relief="flat")
    s.map("Treeview.Heading", background=[("active", SURFACE_ALT)])

    s.configure("TNotebook", background=BG, borderwidth=0)
    s.configure("TNotebook.Tab", background=SURFACE_ALT, foreground=MUTED, padding=(16, 7), borderwidth=0,
                font=(FONT, 9, "bold"))
    s.map("TNotebook.Tab", background=[("selected", SURFACE)], foreground=[("selected", TEXT)])

    s.configure("TEntry", fieldbackground=SURFACE_ALT, foreground=TEXT, insertcolor=TEXT, bordercolor=BORDER)
    s.configure("Vertical.TScrollbar", background=SURFACE_ALT, troughcolor=SURFACE, bordercolor=SURFACE,
                arrowcolor=MUTED)
