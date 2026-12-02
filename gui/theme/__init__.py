"""Visual theme: colour palettes, stylesheet, icons and runtime theme switching."""

from gui.theme.manager import (
    apply_theme,
    bind_icon,
    current,
    on_theme_changed,
    saved_theme_name,
    settings,
)
from gui.theme.palette import DARK, LIGHT, THEMES, Palette

__all__ = [
    "DARK",
    "LIGHT",
    "THEMES",
    "Palette",
    "apply_theme",
    "bind_icon",
    "current",
    "on_theme_changed",
    "saved_theme_name",
    "settings",
]
