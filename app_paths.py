"""Resolve runtime resources and writable directories (source run and PyInstaller build)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "DomainIntelligence"


def resource_path(relative_path: str | Path) -> Path:
    """Return the path of a read-only resource bundled with the application."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative_path


def get_app_data_dir() -> Path:
    """Return the writable base folder (project from source, LocalAppData for the EXE)."""
    if getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        path = base / APP_NAME
    else:
        path = Path(__file__).resolve().parent
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_writable_dir(name: str) -> Path:
    """Return (and create) a writable sub-folder of the application data folder."""
    path = get_app_data_dir() / name
    path.mkdir(parents=True, exist_ok=True)
    return path
