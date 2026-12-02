"""Common scaffolding for the pages shown in the main window."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget


class Page(QScrollArea):
    """Scrollable page with title metadata used by the window header and sidebar."""

    key = ""
    title = ""
    subtitle = ""
    icon = ""

    # Short message for the window status bar.
    status_message = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("pageScroll")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)

        body = QWidget()
        body.setObjectName("pageBody")
        self.content = QVBoxLayout(body)
        self.content.setContentsMargins(28, 24, 28, 28)
        self.content.setSpacing(18)
        self.setWidget(body)

    def on_shown(self) -> None:
        """Hook called each time the page becomes visible."""
