"""Left navigation column with brand, page links and author credit."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app_info import APP_NAME, AUTHOR, VERSION
from gui.theme import bind_icon
from gui.theme.icons import logo_pixmap
from gui.widgets.common import label


class Sidebar(QFrame):
    """Navigation menu. Emits ``page_selected(key)`` when an entry is clicked."""

    page_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(236)
        self._buttons: dict[str, QPushButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 18, 14, 14)
        layout.setSpacing(2)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(36))
        logo.setFixedSize(36, 36)
        brand.addWidget(logo)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label(APP_NAME, "brandName"))
        names.addWidget(label("THREAT & BRAND MONITORING", "brandTag"))
        brand.addLayout(names, 1)
        layout.addLayout(brand)
        layout.addSpacing(10)

        self._items_layout = layout

    def add_section(self, title: str) -> None:
        self._items_layout.addWidget(label(title.upper(), "navSection"))

    def add_page(self, key: str, title: str, icon_name: str) -> QPushButton:
        button = QPushButton(f"  {title}")
        button.setObjectName("navButton")
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setMinimumHeight(38)
        bind_icon(button, icon_name, role="text_secondary", size=18, active_role="accent")
        button.clicked.connect(lambda: self.page_selected.emit(key))
        self._group.addButton(button)
        self._buttons[key] = button
        self._items_layout.addWidget(button)
        return button

    def finish(self) -> None:
        """Push the author footer to the bottom once all pages are added."""
        self._items_layout.addStretch()
        footer = QFrame()
        footer.setObjectName("sidebarFooter")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(6, 14, 6, 2)
        footer_layout.setSpacing(2)
        footer_layout.addWidget(label("Sviluppato da", "footerCaption"))
        footer_layout.addWidget(label(AUTHOR, "footerAuthor"))
        footer_layout.addWidget(label(f"Versione {VERSION}", "footerVersion"))
        self._items_layout.addWidget(footer)

    def select(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None:
            button.setChecked(True)

    def page_keys(self) -> list[str]:
        return list(self._buttons)

    def button(self, key: str) -> QPushButton | None:
        return self._buttons.get(key)
