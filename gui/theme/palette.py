"""Colour tokens for the dark and light themes.

Every colour used by the interface comes from a :class:`Palette`, so a theme
is changed in one place and widgets never hard-code hexadecimal values.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    """Semantic colour roles shared by the stylesheet and custom-painted widgets."""

    name: str

    # Surfaces, from the window background up to raised elements.
    window: str
    sidebar: str
    surface: str
    surface_alt: str
    surface_hover: str

    border: str
    border_strong: str

    text: str
    text_secondary: str
    text_muted: str

    # Brand colour and the text drawn on top of it.
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_subtle: str
    accent_text: str

    # Status colours, each with a tinted background for badges and banners.
    success: str
    success_subtle: str
    warning: str
    warning_subtle: str
    danger: str
    danger_subtle: str
    info: str
    info_subtle: str

    selection: str
    scrollbar: str


DARK = Palette(
    name="dark",
    window="#0B1120",
    sidebar="#080D1A",
    surface="#111827",
    surface_alt="#0E1526",
    surface_hover="#1A2336",
    border="#1E293B",
    border_strong="#334155",
    text="#E5E9F0",
    text_secondary="#A0AABB",
    text_muted="#6B7588",
    accent="#10B981",
    accent_hover="#34D399",
    accent_pressed="#059669",
    accent_subtle="#0C2A25",
    accent_text="#03140E",
    success="#34D399",
    success_subtle="#0C2A25",
    warning="#FBBF24",
    warning_subtle="#2A2111",
    danger="#F87171",
    danger_subtle="#2C1518",
    info="#60A5FA",
    info_subtle="#0F1E37",
    selection="#14463F",
    scrollbar="#2B3649",
)

LIGHT = Palette(
    name="light",
    window="#F3F5F9",
    sidebar="#FFFFFF",
    surface="#FFFFFF",
    surface_alt="#F8FAFC",
    surface_hover="#EEF2F7",
    border="#E2E8F0",
    border_strong="#CBD5E1",
    text="#0F172A",
    text_secondary="#475569",
    text_muted="#8A97AB",
    accent="#047857",
    accent_hover="#065F46",
    accent_pressed="#064E3B",
    accent_subtle="#E8F7F1",
    accent_text="#FFFFFF",
    success="#047857",
    success_subtle="#E8F7F1",
    warning="#B45309",
    warning_subtle="#FEF6E7",
    danger="#DC2626",
    danger_subtle="#FDEEEE",
    info="#2563EB",
    info_subtle="#EBF2FE",
    selection="#CDEFE2",
    scrollbar="#CBD5E1",
)

THEMES = {DARK.name: DARK, LIGHT.name: LIGHT}


def rgba(hex_colour: str, alpha: float) -> str:
    """Return a stylesheet ``rgba()`` value for a ``#RRGGBB`` colour."""
    value = hex_colour.lstrip("#")
    red, green, blue = (int(value[index : index + 2], 16) for index in (0, 2, 4))
    return f"rgba({red}, {green}, {blue}, {alpha})"
