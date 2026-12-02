"""Line icons drawn as inline SVG and rendered at runtime in any colour.

Keeping the icons in code avoids shipping image files with the PyInstaller
build and lets every icon follow the active theme.
"""

from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_STROKE = (
    'fill="none" stroke="{c}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
)

# 24x24 artwork. "{c}" is replaced with the requested colour.
_ICONS = {
    "radar": (
        '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4.5"/>'
        '<path d="M12 12L18.4 5.6"/><circle cx="12" cy="12" r="1.3" fill="{c}"/>'
    ),
    "chart": '<path d="M3 20h18M6 20v-8M11 20V5M16 20v-5M20.5 20V9"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>',
    "calendar": (
        '<rect x="3.5" y="5" width="17" height="15.5" rx="2.2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>'
    ),
    "camera": (
        '<rect x="3" y="7" width="18" height="13" rx="2.2"/>'
        '<path d="M8 7l1.6-3h4.8L16 7"/><circle cx="12" cy="13.5" r="3.4"/>'
    ),
    "sliders": (
        '<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/>'
        '<circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/>'
        '<circle cx="17" cy="18" r="2"/>'
    ),
    "info": (
        '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/>'
        '<circle cx="12" cy="7.6" r="0.9" fill="{c}"/>'
    ),
    "globe": (
        '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="3.8" ry="9"/>'
        '<path d="M3.5 9h17M3.5 15h17"/>'
    ),
    "network": (
        '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/>'
        '<circle cx="12" cy="19" r="2"/><circle cx="19" cy="19" r="2"/>'
        '<path d="M12 7v10M12 12H5v5M12 12h7v5"/>'
    ),
    "layers": (
        '<rect x="8" y="8" width="12.5" height="12.5" rx="2.2"/>'
        '<path d="M16 8V5.7A2.2 2.2 0 0 0 13.8 3.5H5.7A2.2 2.2 0 0 0 3.5 5.7v8.1'
        'A2.2 2.2 0 0 0 5.7 16H8"/>'
    ),
    "shield": (
        '<path d="M12 3l7.5 3v5.8c0 4.6-3.1 7.9-7.5 9.2-4.4-1.3-7.5-4.6-7.5-9.2V6z"/>'
        '<path d="M12 8.5v4.5"/><circle cx="12" cy="16" r="0.9" fill="{c}"/>'
    ),
    "shield_check": (
        '<path d="M12 3l7.5 3v5.8c0 4.6-3.1 7.9-7.5 9.2-4.4-1.3-7.5-4.6-7.5-9.2V6z"/>'
        '<path d="M8.6 12.2l2.4 2.4 4.4-4.6"/>'
    ),
    "image": (
        '<rect x="3" y="4" width="18" height="16" rx="2.2"/>'
        '<circle cx="9" cy="10" r="1.8"/><path d="M21 16l-5-5-9.5 9"/>'
    ),
    "hash": '<path d="M5 9h15M4 15h15M10.5 4L8.5 20M15.5 4l-2 16"/>',
    "compare": (
        '<rect x="3" y="5" width="7.5" height="14" rx="1.6"/>'
        '<rect x="13.5" y="5" width="7.5" height="14" rx="1.6"/>'
    ),
    "tag": (
        '<path d="M3.5 12.2V4.5a1 1 0 0 1 1-1h7.7l8.3 8.3a1.5 1.5 0 0 1 0 2.1l-6.4 6.4'
        'a1.5 1.5 0 0 1-2.1 0z"/><circle cx="8" cy="8" r="1.3"/>'
    ),
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.3-4.3"/>',
    "play": '<path d="M8 5.5v13l10.5-6.5z" fill="{c}"/>',
    "stop": '<rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="{c}"/>',
    "download": '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>',
    "clipboard": (
        '<rect x="5.5" y="4.5" width="13" height="16.5" rx="2.2"/>'
        '<rect x="9" y="2.8" width="6" height="3.6" rx="1"/><path d="M9 11h6M9 15h4"/>'
    ),
    "refresh": '<path d="M20 12a8 8 0 1 1-2.4-5.7M20 4v5h-5"/>',
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="M8.2 12.4l2.6 2.6 5-5.2"/>',
    "x_circle": '<circle cx="12" cy="12" r="9"/><path d="M9.2 9.2l5.6 5.6M14.8 9.2l-5.6 5.6"/>',
    "alert": (
        '<path d="M12 3.5L2.8 19.5h18.4z"/><path d="M12 10v4.2"/>'
        '<circle cx="12" cy="17" r="0.9" fill="{c}"/>'
    ),
    "minus_circle": '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
    "pending": '<circle cx="12" cy="12" r="8.5" stroke-dasharray="3 3.2"/>',
    "running": (
        '<circle cx="12" cy="12" r="8.5" opacity="0.35"/><path d="M12 3.5a8.5 8.5 0 0 1 8.5 8.5"/>'
    ),
    "trash": (
        '<path d="M4 7h16M10 3.8h4M6.2 7l.9 12.2a1.8 1.8 0 0 0 1.8 1.6h6.2a1.8 1.8 0 0 0 1.8-1.6'
        'L17.8 7M10 11v6M14 11v6"/>'
    ),
    "power": '<path d="M12 3v8"/><path d="M6.6 6.6a7.8 7.8 0 1 0 10.8 0"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "folder": (
        '<path d="M3 7.2A2.2 2.2 0 0 1 5.2 5h4l2 2.2h7.6A2.2 2.2 0 0 1 21 9.4v8.4'
        'a2.2 2.2 0 0 1-2.2 2.2H5.2A2.2 2.2 0 0 1 3 17.8z"/>'
    ),
    "moon": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
    "sun": (
        '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2'
        'M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>'
    ),
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
    "inbox": (
        '<path d="M3 13.5h5l1.6 3h4.8l1.6-3h5"/>'
        '<path d="M5.4 5h13.2L21 13.5v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5z"/>'
    ),
    "chevron_down": '<path d="M6 9l6 6 6-6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "eye": (
        '<path d="M2.5 12S6 5 12 5s9.5 7 9.5 7-3.5 7-9.5 7-9.5-7-9.5-7z"/>'
        '<circle cx="12" cy="12" r="3"/>'
    ),
}

_LOGO = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#34D399"/>
      <stop offset="1" stop-color="#047857"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="60" height="60" rx="15" fill="url(#g)"/>
  <circle cx="32" cy="32" r="17" fill="none" stroke="#ffffff" stroke-opacity="0.35"
          stroke-width="3"/>
  <circle cx="32" cy="32" r="8.5" fill="none" stroke="#ffffff" stroke-opacity="0.7"
          stroke-width="3"/>
  <path d="M32 32L45 19" stroke="#ffffff" stroke-width="3.4" stroke-linecap="round"/>
  <circle cx="32" cy="32" r="3.6" fill="#ffffff"/>
  <circle cx="45" cy="19" r="3" fill="#ffffff"/>
</svg>
"""


def icon_names() -> list[str]:
    """Return every available icon name (used by tests and previews)."""
    return sorted(_ICONS)


def _svg(name: str, colour: str) -> bytes:
    body = _ICONS[name].replace("{c}", colour)
    stroke = _STROKE.replace("{c}", colour)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><g {stroke}>{body}</g></svg>'
    ).encode()


def _render(svg: bytes, size: int, scale: int = 2) -> QPixmap:
    renderer = QSvgRenderer(QByteArray(svg))
    pixmap = QPixmap(size * scale, size * scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter, QRectF(0, 0, size * scale, size * scale))
    painter.end()
    pixmap.setDevicePixelRatio(scale)
    return pixmap


@lru_cache(maxsize=512)
def pixmap(name: str, colour: str, size: int = 18) -> QPixmap:
    """Render one icon as a high-DPI pixmap in the given colour."""
    if name not in _ICONS:
        raise KeyError(f"Icona sconosciuta: {name}")
    return _render(_svg(name, colour), size)


def icon(name: str, colour: str, size: int = 18, active_colour: str | None = None) -> QIcon:
    """Build a QIcon, optionally with a different colour for checked/active states."""
    result = QIcon(pixmap(name, colour, size))
    if active_colour:
        active = pixmap(name, active_colour, size)
        result.addPixmap(active, QIcon.Mode.Normal, QIcon.State.On)
        result.addPixmap(active, QIcon.Mode.Active, QIcon.State.On)
    return result


@lru_cache(maxsize=8)
def logo_pixmap(size: int = 36) -> QPixmap:
    """Render the application logo."""
    return _render(_LOGO.encode(), size, scale=3)


def logo_icon() -> QIcon:
    """Application icon used for the window and the taskbar."""
    result = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        result.addPixmap(logo_pixmap(size))
    return result
