"""Arranque de la aplicación: configuración, logging y ventana principal."""
from __future__ import annotations

import logging
import tkinter as tk

from instaunfollow.config.settings import Settings
from instaunfollow.ui.main_window import MainWindow


def run() -> None:
    settings = Settings.load()
    logging.basicConfig(
        filename=settings.data_dir / "app.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    root = tk.Tk()
    MainWindow(root, settings)
    root.mainloop()
