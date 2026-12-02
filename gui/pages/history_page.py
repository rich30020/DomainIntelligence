"""History page: stored scans with search and a detail dialog."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox, QWidget

from gui.pages.base import Page
from gui.presentation import format_timestamp, scan_status
from gui.scan_details_dialog import ScanDetailsDialog
from gui.widgets import Card, Cell, FilterableTable, icon_button


class HistoryPage(Page):
    """Lists past scans from the database."""

    key = "history"
    title = "Cronologia"
    subtitle = "Tutte le scansioni salvate sul computer"
    icon = "clock"

    def __init__(self, database_service=None, parent: QWidget | None = None):
        super().__init__(parent)
        self.database_service = database_service

        card = Card("Scansioni salvate", "Doppio clic su una riga per aprire i dettagli")
        self.open_button = icon_button("Apri dettagli", "eye")
        self.open_button.clicked.connect(self.open_selected)
        self.open_button.setEnabled(False)
        card.add_action(self.open_button)
        self.refresh_button = icon_button("Aggiorna", "refresh")
        self.refresh_button.clicked.connect(self.load_history)
        card.add_action(self.refresh_button)

        self.view = FilterableTable(
            ["Data", "Dominio", "Stato", "Moduli", "Evidenze", "ID scansione"],
            "Cerca per dominio, stato o ID…",
            ("scansione", "scansioni"),
        )
        self.history_table = self.view.table
        self.history_table.setMinimumHeight(460)
        self.history_table.cellDoubleClicked.connect(self.show_scan_details)
        self.history_table.itemSelectionChanged.connect(
            lambda: self.open_button.setEnabled(bool(self.history_table.selectedItems()))
        )
        card.body.addWidget(self.view)
        self.content.addWidget(card, 1)

    def load_history(self) -> None:
        """Refresh the table from the database."""
        if self.database_service is None:
            return
        try:
            history = self.database_service.get_scan_history()
        except Exception as exc:
            self.status_message.emit(f"Errore caricamento cronologia: {exc}")
            return
        rows = []
        for item in history:
            status_text, tone = scan_status(item.get("status"))
            rows.append(
                [
                    Cell(format_timestamp(item.get("started_at")), data=item["scan_id"]),
                    Cell(str(item["domain"]), bold=True),
                    Cell(status_text, tone),
                    item.get("modules_count", 0),
                    item.get("findings_count", 0),
                    Cell(str(item["scan_id"]), "muted"),
                ]
            )
        self.view.set_rows(rows)

    def open_selected(self) -> None:
        row = self.history_table.currentRow()
        if row >= 0:
            self.show_scan_details(row, 0)

    def show_scan_details(self, row: int, column: int = 0) -> None:
        """Open the detail dialog for the scan on ``row``."""
        if self.database_service is None:
            return
        item = self.history_table.item(row, 0)
        if item is None:
            return
        scan_id = item.data(Qt.ItemDataRole.UserRole)
        try:
            details = self.database_service.get_scan_details(scan_id)
        except Exception as exc:
            QMessageBox.warning(self, "Errore", f"Impossibile caricare i dettagli:\n{exc}")
            return
        if details is None:
            QMessageBox.information(self, "Dettagli", "Scansione non trovata.")
            return
        ScanDetailsDialog(details, self).exec()

    def on_shown(self) -> None:
        self.load_history()
