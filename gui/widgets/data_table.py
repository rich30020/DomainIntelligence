"""Read-only data table with coloured status cells and a built-in text filter."""

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.theme import bind_icon, current, on_theme_changed
from gui.widgets.common import label

_TONE_ROLE = Qt.ItemDataRole.UserRole + 1


@dataclass(frozen=True)
class Cell:
    """A table value with an optional semantic colour and stored data."""

    text: str
    tone: str | None = None  # success, warning, danger, info, accent, muted
    data: object = None
    bold: bool = False


_TONES = {
    "success": "success",
    "warning": "warning",
    "danger": "danger",
    "info": "info",
    "accent": "accent",
    "muted": "text_muted",
}


class DataTable(QTableWidget):
    """QTableWidget preconfigured for result lists."""

    def __init__(self, headers: list[str], parent: QWidget | None = None):
        super().__init__(0, len(headers), parent)
        self.setHorizontalHeaderLabels([header.upper() for header in headers])
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setHighlightSections(False)
        # Keep the order supplied by the caller until the user clicks a column.
        header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(36)
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setSortingEnabled(True)
        self.setMinimumHeight(220)
        on_theme_changed(self._recolour)

    def set_rows(self, rows: list[list]) -> None:
        """Replace all rows. Values may be plain values or :class:`Cell` objects."""
        self.setSortingEnabled(False)
        self.setRowCount(len(rows))
        for row_index, values in enumerate(rows):
            for column_index, value in enumerate(values):
                cell = value if isinstance(value, Cell) else Cell(_text(value))
                item = QTableWidgetItem(cell.text)
                item.setToolTip(cell.text)
                if cell.data is not None:
                    item.setData(Qt.ItemDataRole.UserRole, cell.data)
                if cell.tone:
                    item.setData(_TONE_ROLE, cell.tone)
                    item.setForeground(QColor(getattr(current(), _TONES[cell.tone])))
                if cell.bold:
                    font = QFont(item.font())
                    font.setBold(True)
                    item.setFont(font)
                self.setItem(row_index, column_index, item)
        self.setSortingEnabled(True)
        self.resizeColumnsToContents()
        for column in range(self.columnCount() - 1):
            if self.columnWidth(column) > 360:
                self.setColumnWidth(column, 360)

    def _recolour(self, palette) -> None:
        for row in range(self.rowCount()):
            for column in range(self.columnCount()):
                item = self.item(row, column)
                tone = item.data(_TONE_ROLE) if item else None
                if tone:
                    item.setForeground(QColor(getattr(palette, _TONES[tone])))


class FilterableTable(QWidget):
    """A :class:`DataTable` with a search box and a visible row counter."""

    def __init__(
        self,
        headers: list[str],
        placeholder: str = "Filtra…",
        noun: tuple[str, str] = ("elemento", "elementi"),
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._noun = noun
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText(placeholder)
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(340)
        search_icon = self.search.addAction(QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        bind_icon(search_icon, "search", role="text_muted", size=16)
        self.search.textChanged.connect(self._apply_filter)
        toolbar.addWidget(self.search)
        toolbar.addStretch()
        self.counter = label("", "muted")
        toolbar.addWidget(self.counter)
        layout.addLayout(toolbar)

        self.table = DataTable(headers)
        layout.addWidget(self.table, 1)
        self._summary = ""
        self._update_counter()

    def set_rows(self, rows: list[list], summary: str = "") -> None:
        self._summary = summary
        self.table.set_rows(rows)
        self._apply_filter(self.search.text())

    def _apply_filter(self, text: str) -> None:
        needle = text.strip().lower()
        for row in range(self.table.rowCount()):
            values = (
                self.table.item(row, column).text().lower()
                for column in range(self.table.columnCount())
                if self.table.item(row, column) is not None
            )
            self.table.setRowHidden(row, bool(needle) and not any(needle in v for v in values))
        self._update_counter()

    def _update_counter(self) -> None:
        total = self.table.rowCount()
        visible = sum(1 for row in range(total) if not self.table.isRowHidden(row))
        singular, plural = self._noun
        noun = singular if total == 1 else plural
        text = f"{total} {noun}" if visible == total else f"{visible} di {total} {plural}"
        self.counter.setText(f"{text}  ·  {self._summary}" if self._summary else text)


def _text(value) -> str:
    if value is None or value == "":
        return "—"
    return str(value)
