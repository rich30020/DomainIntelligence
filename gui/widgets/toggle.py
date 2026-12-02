"""Animated on/off switch with the same API as a checkable button."""

from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QAbstractButton, QWidget

from gui.theme import current


class ToggleSwitch(QAbstractButton):
    """Painted switch: use ``setChecked``, ``isChecked`` and ``toggled`` as with QCheckBox."""

    def __init__(self, checked: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._offset = 1.0 if checked else 0.0
        self._animation = QPropertyAnimation(self, b"offset", self)
        self._animation.setDuration(140)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.toggled.connect(self._animate)

    def sizeHint(self) -> QSize:
        return QSize(38, 22)

    def _get_offset(self) -> float:
        return self._offset

    def _set_offset(self, value: float) -> None:
        self._offset = value
        self.update()

    offset = Property(float, _get_offset, _set_offset)

    def _animate(self, checked: bool) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._offset)
        self._animation.setEndValue(1.0 if checked else 0.0)
        self._animation.start()

    def paintEvent(self, event) -> None:
        palette = current()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)

        track = QRectF(1, 1, 36, 20)
        off_colour = QColor(palette.border_strong)
        on_colour = QColor(palette.accent)
        if not self.isEnabled():
            on_colour = off_colour = QColor(palette.border)
        colour = QColor(
            round(off_colour.red() + (on_colour.red() - off_colour.red()) * self._offset),
            round(off_colour.green() + (on_colour.green() - off_colour.green()) * self._offset),
            round(off_colour.blue() + (on_colour.blue() - off_colour.blue()) * self._offset),
        )
        painter.setBrush(colour)
        painter.drawRoundedRect(track, 10, 10)

        knob_x = 3 + self._offset * 16
        painter.setBrush(QColor("#FFFFFF"))
        painter.drawEllipse(QRectF(knob_x, 3, 16, 16))

        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QColor(palette.accent_hover))
            painter.drawRoundedRect(track.adjusted(-0.5, -0.5, 0.5, 0.5), 10.5, 10.5)
        painter.end()
