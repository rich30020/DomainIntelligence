"""Small building blocks shared by every page: cards, badges, banners, metrics."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from gui.theme import bind_icon


def repolish(widget: QWidget) -> None:
    """Re-evaluate the stylesheet after a dynamic property changed."""
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def label(text: str = "", object_name: str | None = None, wrap: bool = False) -> QLabel:
    """Create a QLabel with an optional style role."""
    widget = QLabel(text)
    if object_name:
        widget.setObjectName(object_name)
    widget.setWordWrap(wrap)
    return widget


def icon_button(
    text: str, icon_name: str | None = None, object_name: str | None = None
) -> QPushButton:
    """Create a push button with a themed icon and a pointing-hand cursor."""
    button = QPushButton(text)
    if object_name:
        button.setObjectName(object_name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    if icon_name:
        role = {
            "primaryButton": "accent_text",
            "dangerButton": "danger",
        }.get(object_name or "", "text_secondary")
        bind_icon(button, icon_name, role=role, size=16)
    return button


class Card(QFrame):
    """Rounded surface with an optional title row and a body layout."""

    def __init__(self, title: str = "", subtitle: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(20, 18, 20, 20)
        self._layout.setSpacing(14)

        self.header = QHBoxLayout()
        self.header.setSpacing(8)
        self._header_added = False
        if title or subtitle:
            titles = QVBoxLayout()
            titles.setSpacing(2)
            if title:
                titles.addWidget(label(title, "cardTitle"))
            if subtitle:
                titles.addWidget(label(subtitle, "cardSubtitle", wrap=True))
            self.header.addLayout(titles, 1)
            self._ensure_header()

    @property
    def body(self) -> QVBoxLayout:
        return self._layout

    def _ensure_header(self) -> None:
        if not self._header_added:
            self._layout.insertLayout(0, self.header)
            self._header_added = True

    def add_action(self, widget: QWidget) -> None:
        """Place a widget (usually a button) on the right side of the title row."""
        self._ensure_header()
        self.header.addWidget(widget, 0, Qt.AlignmentFlag.AlignTop)


class Badge(QLabel):
    """Pill-shaped status label. Variants: neutral, success, warning, danger, info, accent."""

    def __init__(self, text: str = "", variant: str = "neutral", parent: QWidget | None = None):
        super().__init__(text, parent)
        self.setObjectName("badge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.set_variant(variant)

    def set_state(self, text: str, variant: str) -> None:
        self.setText(text)
        self.set_variant(variant)

    def set_variant(self, variant: str) -> None:
        self.setProperty("variant", variant)
        repolish(self)


class Banner(QFrame):
    """Highlighted notice with an icon, used for safety and legal information."""

    def __init__(self, text: str, variant: str = "info", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("banner")
        self.setProperty("variant", variant)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)
        icon = QLabel()
        icon.setFixedSize(20, 20)
        bind_icon(icon, "shield_check" if variant == "info" else "alert", role=variant, size=20)
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)
        layout.addWidget(label(text, "bannerText", wrap=True), 1)


class MetricCard(QFrame):
    """Key figure with an icon, a large value, a caption and an optional hint."""

    def __init__(self, icon_name: str, caption: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("metricCard")
        self.setMinimumHeight(104)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(14)

        icon = QLabel()
        icon.setObjectName("metricIcon")
        icon.setFixedSize(38, 38)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bind_icon(icon, icon_name, role="accent", size=20)
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)

        texts = QVBoxLayout()
        texts.setSpacing(1)
        self.value = label("—", "metricValue")
        self.caption = label(caption, "metricCaption")
        self.hint = label("", "metricHint")
        texts.addWidget(self.value)
        texts.addWidget(self.caption)
        texts.addWidget(self.hint)
        texts.addStretch()
        layout.addLayout(texts, 1)

    def set_value(self, value: str, hint: str = "") -> None:
        self.value.setText(value)
        self.hint.setText(hint)


class EmptyState(QFrame):
    """Centered placeholder shown before there is any data to display."""

    def __init__(
        self,
        icon_name: str,
        title: str,
        text: str,
        action: QPushButton | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("emptyState")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 48, 24, 48)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel()
        icon.setObjectName("emptyIcon")
        icon.setFixedSize(56, 56)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bind_icon(icon, icon_name, role="text_secondary", size=26)
        layout.addWidget(icon, 0, Qt.AlignmentFlag.AlignHCenter)

        title_label = label(title, "emptyTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        text_label = label(text, "emptyText", wrap=True)
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setFixedWidth(440)
        layout.addWidget(text_label, 0, Qt.AlignmentFlag.AlignHCenter)
        if action is not None:
            layout.addSpacing(6)
            layout.addWidget(action, 0, Qt.AlignmentFlag.AlignHCenter)


def field(caption: str, widget: QWidget) -> QWidget:
    """Stack a small caption above an input widget."""
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    layout.addWidget(label(caption, "fieldLabel"))
    layout.addWidget(widget)
    return container
