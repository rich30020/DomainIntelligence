"""Qt stylesheet generated from a :class:`Palette`."""

import tempfile
from pathlib import Path
from string import Template

from gui.theme import icons
from gui.theme.palette import Palette, rgba

_QSS = Template(
    """
* { outline: none; }

QToolTip {
    background: $surface; color: $text; border: 1px solid $border_strong;
    border-radius: 6px; padding: 6px 8px;
}

QDialog, QMessageBox { background: $surface; }
QMessageBox QLabel { color: $text; }

/* ---------- Layout shell ---------- */
QWidget#appRoot, QStackedWidget#pages { background: $window; }
QScrollArea#pageScroll { background: $window; border: none; }
QWidget#pageBody { background: $window; }

QFrame#sidebar { background: $sidebar; border-right: 1px solid $border; }
QLabel#brandName { color: $text; font-size: 12pt; font-weight: 700; }
QLabel#brandTag { color: $text_muted; font-size: 7.5pt; font-weight: 700; }
QLabel#navSection {
    color: $text_muted; font-size: 7.5pt; font-weight: 700; padding: 16px 12px 6px 12px;
}
QPushButton#navButton {
    text-align: left; padding: 9px 12px; border: none; border-radius: 8px;
    background: transparent; color: $text_secondary; font-weight: 600;
}
QPushButton#navButton:hover { background: $surface_hover; color: $text; }
QPushButton#navButton:checked { background: $accent_subtle; color: $accent; }
QFrame#sidebarFooter { border-top: 1px solid $border; }
QLabel#footerCaption { color: $text_muted; font-size: 7.5pt; }
QLabel#footerAuthor { color: $text; font-size: 9pt; font-weight: 700; }
QLabel#footerVersion { color: $text_muted; font-size: 7.5pt; }

QFrame#pageHeader { background: $window; border-bottom: 1px solid $border; }
QLabel#pageTitle { color: $text; font-size: 16pt; font-weight: 700; }
QLabel#pageSubtitle { color: $text_secondary; font-size: 9.5pt; }

QStatusBar { background: $sidebar; border-top: 1px solid $border; }
QStatusBar::item { border: none; }
QStatusBar QLabel { color: $text_muted; font-size: 8.5pt; padding: 2px 10px; }

/* ---------- Cards ---------- */
QFrame#card { background: $surface; border: 1px solid $border; border-radius: 12px; }
QLabel#cardTitle { color: $text; font-size: 11pt; font-weight: 700; }
QLabel#cardSubtitle { color: $text_secondary; font-size: 9pt; }
QLabel#fieldLabel { color: $text_secondary; font-size: 8.5pt; font-weight: 600; }
QLabel#muted { color: $text_muted; font-size: 8.5pt; }
QLabel#bodyText { color: $text_secondary; }
QLabel#errorText { color: $danger; font-weight: 600; }
QLabel#mono { color: $text_secondary; font-family: "Cascadia Mono", "Consolas", monospace; }

QFrame#metricCard { background: $surface; border: 1px solid $border; border-radius: 12px; }
QLabel#metricIcon { background: $accent_subtle; border-radius: 9px; }
QLabel#metricValue { color: $text; font-size: 19pt; font-weight: 700; }
QLabel#metricCaption { color: $text_secondary; font-size: 8.5pt; font-weight: 600; }
QLabel#metricHint { color: $text_muted; font-size: 8pt; }

QFrame#moduleCard {
    background: $surface_alt; border: 1px solid $border; border-radius: 10px;
}
QFrame#moduleCard:hover { border-color: $border_strong; }
QFrame#moduleCard[checked="true"] { background: $accent_card; border-color: $accent_border; }
QLabel#moduleTitle { color: $text; font-weight: 700; }
QLabel#moduleDescription { color: $text_secondary; font-size: 8.5pt; }
QLabel#moduleIcon { background: $surface_hover; border-radius: 8px; }
QLabel#moduleIcon[checked="true"] { background: $accent_subtle; }

QFrame#stepRow { border: none; border-bottom: 1px solid $border; }
QLabel#stepName { color: $text; font-weight: 600; }
QLabel#stepState { color: $text_muted; font-size: 8.5pt; }

QFrame#emptyState { background: transparent; }
QLabel#emptyTitle { color: $text; font-size: 12pt; font-weight: 700; }
QLabel#emptyText { color: $text_secondary; }
QLabel#emptyIcon { background: $surface_hover; border-radius: 28px; }

QFrame#riskScore { background: $surface_alt; border: 1px solid $border; border-radius: 12px; }
QLabel#riskValue { color: $text; font-size: 30pt; font-weight: 800; }
QLabel#riskLabel { color: $text; font-size: 11pt; font-weight: 700; }

QLabel#preview {
    background: $surface_alt; border: 1px dashed $border_strong; border-radius: 10px;
    color: $text_muted; padding: 12px;
}

/* ---------- Badges and banners ---------- */
QLabel#badge {
    border-radius: 10px; padding: 3px 10px; font-size: 8pt; font-weight: 700;
    background: $surface_hover; color: $text_secondary;
}
QLabel#badge[variant="success"] { background: $success_subtle; color: $success; }
QLabel#badge[variant="warning"] { background: $warning_subtle; color: $warning; }
QLabel#badge[variant="danger"] { background: $danger_subtle; color: $danger; }
QLabel#badge[variant="info"] { background: $info_subtle; color: $info; }
QLabel#badge[variant="accent"] { background: $accent_subtle; color: $accent; }

QFrame#banner { border-radius: 10px; background: $info_subtle; border: 1px solid $info_border; }
QFrame#banner[variant="warning"] {
    background: $warning_subtle; border: 1px solid $warning_border;
}
QLabel#bannerText { color: $text; }

/* ---------- Inputs ---------- */
QLineEdit, QComboBox, QPlainTextEdit, QTextEdit, QTextBrowser {
    background: $surface_alt; color: $text; border: 1px solid $border_strong;
    border-radius: 8px; padding: 7px 10px;
    selection-background-color: $selection; selection-color: $text;
}
QLineEdit:hover, QComboBox:hover { border-color: $text_muted; }
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border-color: $accent; }
QLineEdit:disabled, QComboBox:disabled { color: $text_muted; background: $surface; }
QLineEdit#heroInput { font-size: 12pt; padding: 10px 12px; border-radius: 10px; }
QPlainTextEdit#codeView, QTextBrowser#reportView {
    background: $surface_alt; border: 1px solid $border; border-radius: 10px; padding: 10px;
}
QPlainTextEdit#codeView { font-family: "Cascadia Mono", "Consolas", monospace; font-size: 9pt; }

QComboBox { padding-right: 28px; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: url("$chevron"); width: 12px; height: 12px; }
QComboBox QAbstractItemView {
    background: $surface; color: $text; border: 1px solid $border_strong; padding: 4px;
    selection-background-color: $accent_subtle; selection-color: $text;
}

QCheckBox { color: $text; spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid $border_strong; background: $surface_alt;
}
QCheckBox::indicator:hover { border-color: $accent; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url("$check"); }

/* ---------- Buttons ---------- */
QPushButton {
    background: $surface_alt; color: $text; border: 1px solid $border_strong;
    border-radius: 8px; padding: 7px 14px; font-weight: 600;
}
QPushButton:hover { background: $surface_hover; border-color: $text_muted; }
QPushButton:pressed { background: $border; }
QPushButton:disabled { color: $text_muted; background: $surface; border-color: $border; }

QPushButton#primaryButton {
    background: $accent; color: $accent_text; border: 1px solid $accent; padding: 8px 18px;
}
QPushButton#primaryButton:hover { background: $accent_hover; border-color: $accent_hover; }
QPushButton#primaryButton:pressed { background: $accent_pressed; }
QPushButton#primaryButton:disabled {
    background: $surface_hover; color: $text_muted; border-color: $border;
}
QPushButton#dangerButton { color: $danger; }
QPushButton#dangerButton:hover { background: $danger_subtle; border-color: $danger_border; }
QPushButton#ghostButton {
    background: transparent; border: 1px solid transparent; color: $text_secondary;
}
QPushButton#ghostButton:hover { background: $surface_hover; color: $text; }
QPushButton#segment {
    background: $surface_alt; color: $text_secondary; border: 1px solid $border_strong;
    border-radius: 8px; padding: 8px 16px;
}
QPushButton#segment:checked {
    background: $accent_subtle; color: $accent; border-color: $accent_border;
}

/* ---------- Tabs ---------- */
QTabWidget::pane { border: none; border-top: 1px solid $border; top: -1px; }
QTabWidget::tab-bar { left: 0px; }
QTabBar { background: transparent; }
QTabBar::tab {
    background: transparent; color: $text_secondary; border: none;
    border-bottom: 2px solid transparent; padding: 9px 14px; margin-right: 2px; font-weight: 600;
}
QTabBar::tab:hover { color: $text; }
QTabBar::tab:selected { color: $accent; border-bottom: 2px solid $accent; }
QTabBar QToolButton { background: $surface; border: 1px solid $border; border-radius: 4px; }

/* ---------- Tables and trees ---------- */
QTableView, QTreeView {
    background: $surface; alternate-background-color: $surface_alt; color: $text;
    border: 1px solid $border; border-radius: 10px; gridline-color: transparent;
    selection-background-color: $accent_subtle; selection-color: $text;
}
QTableView::item, QTreeView::item { padding: 4px 8px; border: none; }
QTableView::item:selected, QTreeView::item:selected { background: $accent_subtle; color: $text; }
QHeaderView { background: transparent; }
QHeaderView::section {
    background: $surface_alt; color: $text_muted; border: none;
    border-bottom: 1px solid $border; padding: 9px 8px; font-size: 8pt; font-weight: 700;
}
QTableCornerButton::section { background: $surface_alt; border: none; }

/* ---------- Progress and scrollbars ---------- */
QProgressBar {
    background: $surface_hover; border: none; border-radius: 3px;
    max-height: 6px; min-height: 6px; color: transparent;
}
QProgressBar::chunk { background: $accent; border-radius: 3px; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: $scrollbar; border-radius: 3px; min-height: 32px; }
QScrollBar::handle:horizontal { background: $scrollbar; border-radius: 3px; min-width: 32px; }
QScrollBar::handle:hover { background: $text_muted; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: none; }

QSplitter::handle { background: $border; }
QMenu { background: $surface; color: $text; border: 1px solid $border_strong; padding: 4px; }
QMenu::item { padding: 6px 18px; border-radius: 6px; }
QMenu::item:selected { background: $accent_subtle; }
"""
)


def _asset_dir() -> Path:
    path = Path(tempfile.gettempdir()) / "domain_intelligence_theme"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _write_asset(name: str, colour: str, size: int) -> str:
    """Render an icon to a PNG that the stylesheet can reference with ``url()``."""
    target = _asset_dir() / f"{name}_{colour.lstrip('#')}_{size}.png"
    if not target.exists():
        icons.pixmap(name, colour, size).save(str(target), "PNG")
    return target.as_posix()


def build_stylesheet(palette: Palette) -> str:
    """Return the complete application stylesheet for ``palette``."""
    tokens = {field: getattr(palette, field) for field in palette.__dataclass_fields__}
    tokens.update(
        accent_card=rgba(palette.accent, 0.07),
        accent_border=rgba(palette.accent, 0.55),
        info_border=rgba(palette.info, 0.35),
        warning_border=rgba(palette.warning, 0.35),
        danger_border=rgba(palette.danger, 0.45),
        check=_write_asset("check", palette.accent_text, 14),
        chevron=_write_asset("chevron_down", palette.text_secondary, 14),
    )
    return _QSS.substitute(tokens)
