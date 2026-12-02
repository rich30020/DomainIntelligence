"""Selectable card describing one analysis module."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from gui.theme import bind_icon
from gui.widgets.common import label, repolish
from gui.widgets.toggle import ToggleSwitch


class ModuleCard(QFrame):
    """Clickable card with icon, name, description and an on/off switch."""

    toggled = Signal(bool)

    def __init__(
        self,
        key: str,
        title: str,
        description: str,
        icon_name: str,
        checked: bool = False,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.key = key
        self.title = title
        self.setObjectName("moduleCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(70)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        self._icon = QLabel()
        self._icon.setObjectName("moduleIcon")
        self._icon.setFixedSize(36, 36)
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bind_icon(self._icon, icon_name, role="accent", size=19)
        layout.addWidget(self._icon, 0, Qt.AlignmentFlag.AlignVCenter)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        texts.addWidget(label(title, "moduleTitle"))
        texts.addWidget(label(description, "moduleDescription", wrap=True))
        layout.addLayout(texts, 1)

        self.switch = ToggleSwitch(checked)
        self.switch.setAccessibleName(title)
        self.switch.toggled.connect(self._on_toggled)
        layout.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignVCenter)
        self._sync(checked)

    def isChecked(self) -> bool:
        return self.switch.isChecked()

    def setChecked(self, checked: bool) -> None:
        self.switch.setChecked(checked)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self.switch.toggle()
        super().mouseReleaseEvent(event)

    def _on_toggled(self, checked: bool) -> None:
        self._sync(checked)
        self.toggled.emit(checked)

    def _sync(self, checked: bool) -> None:
        value = "true" if checked else "false"
        self.setProperty("checked", value)
        self._icon.setProperty("checked", value)
        repolish(self)
        repolish(self._icon)
