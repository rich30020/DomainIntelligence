"""Apply a theme to the running application and keep icons in sync with it.

The module keeps the active :class:`Palette` and a registry of widgets whose
icons or colours depend on it. Widgets can be created before or after a theme
is applied (tests create windows without calling :func:`apply_theme`).
"""

from collections.abc import Callable
from weakref import WeakMethod, ref

from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QAbstractButton, QApplication, QLabel

from app_info import APP_ID, AUTHOR
from gui.theme import icons
from gui.theme.palette import DARK, THEMES, Palette
from gui.theme.stylesheet import build_stylesheet

_current: Palette = DARK
_icon_bindings: list[tuple] = []
_listeners: list = []

_FONT_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "Inter", "Helvetica Neue", "Arial"]


def current() -> Palette:
    """Return the active palette."""
    return _current


def settings() -> QSettings:
    """Persistent user preferences (registry on Windows)."""
    return QSettings(AUTHOR, APP_ID)


def saved_theme_name() -> str:
    """Return the theme chosen by the user, defaulting to dark."""
    name = str(settings().value("appearance/theme", DARK.name))
    return name if name in THEMES else DARK.name


def apply_theme(name: str, app: QApplication | None = None, persist: bool = True) -> Palette:
    """Activate a theme: stylesheet, Qt palette, icons and custom widgets."""
    global _current
    app = app or QApplication.instance()
    _current = THEMES.get(name, DARK)

    if app is not None:
        app.setStyle("Fusion")
        font = QFont()
        font.setFamilies(_FONT_FAMILIES)
        font.setPointSizeF(10)
        app.setFont(font)
        app.setPalette(_qt_palette(_current))
        app.setStyleSheet(build_stylesheet(_current))

    if persist:
        settings().setValue("appearance/theme", _current.name)

    _refresh_icons()
    for listener in list(_listeners):
        callback = listener()
        if callback is None:
            _listeners.remove(listener)
        else:
            callback(_current)
    return _current


def on_theme_changed(callback: Callable[[Palette], None]) -> None:
    """Call ``callback(palette)`` after every theme change (held weakly)."""
    holder = WeakMethod(callback) if hasattr(callback, "__self__") else ref(callback)
    _listeners.append(holder)


def bind_icon(
    widget: QAbstractButton | QLabel,
    name: str,
    role: str = "text_secondary",
    size: int = 18,
    active_role: str | None = None,
) -> None:
    """Show icon ``name`` on ``widget`` in colour ``role`` and recolour it on theme change."""
    _icon_bindings.append((ref(widget), name, role, size, active_role))
    _set_icon(widget, name, role, size, active_role)


def _set_icon(widget, name, role, size, active_role) -> None:
    colour = getattr(_current, role)
    if isinstance(widget, QLabel):
        widget.setPixmap(icons.pixmap(name, colour, size))
        return
    active = getattr(_current, active_role) if active_role else None
    widget.setIcon(icons.icon(name, colour, size, active_colour=active))


def _refresh_icons() -> None:
    alive = []
    for binding in _icon_bindings:
        widget = binding[0]()
        if widget is None:
            continue
        try:
            _set_icon(widget, *binding[1:])
        except RuntimeError:
            # The C++ object was deleted while the Python wrapper survived.
            continue
        alive.append(binding)
    _icon_bindings[:] = alive


def _qt_palette(palette: Palette) -> QPalette:
    """Mirror the theme in QPalette for areas that stylesheets do not reach."""
    qt = QPalette()
    roles = {
        QPalette.ColorRole.Window: palette.window,
        QPalette.ColorRole.WindowText: palette.text,
        QPalette.ColorRole.Base: palette.surface,
        QPalette.ColorRole.AlternateBase: palette.surface_alt,
        QPalette.ColorRole.Text: palette.text,
        QPalette.ColorRole.Button: palette.surface_alt,
        QPalette.ColorRole.ButtonText: palette.text,
        QPalette.ColorRole.ToolTipBase: palette.surface,
        QPalette.ColorRole.ToolTipText: palette.text,
        QPalette.ColorRole.PlaceholderText: palette.text_muted,
        QPalette.ColorRole.Highlight: palette.selection,
        QPalette.ColorRole.HighlightedText: palette.text,
        QPalette.ColorRole.Link: palette.accent,
        QPalette.ColorRole.BrightText: palette.danger,
    }
    for role, colour in roles.items():
        qt.setColor(role, QColor(colour))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText):
        qt.setColor(QPalette.ColorGroup.Disabled, role, QColor(palette.text_muted))
    return qt
