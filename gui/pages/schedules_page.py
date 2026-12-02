"""Scheduled monitoring page: create, pause and delete recurring passive scans."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from gui.pages.base import Page
from gui.presentation import PASSIVE_SCHEDULE_MODULES, format_timestamp
from gui.widgets import Card, Cell, DataTable, ToggleSwitch, field, icon_button, label

_INTERVALS = (
    ("Ogni 15 minuti", 15),
    ("Ogni 30 minuti", 30),
    ("Ogni ora", 60),
    ("Ogni 3 ore", 180),
    ("Ogni 6 ore", 360),
    ("Ogni 12 ore", 720),
    ("Ogni 24 ore", 1440),
    ("Ogni 7 giorni", 10080),
    ("Ogni 30 giorni", 43200),
)


class SchedulesPage(Page):
    """Manages recurring scans persisted by DatabaseService."""

    key = "schedules"
    title = "Pianificazioni"
    subtitle = "Controlli ricorrenti eseguiti automaticamente mentre l'app è aperta"
    icon = "calendar"

    def __init__(self, database_service=None, scheduled_scan_manager=None, parent=None):
        super().__init__(parent)
        self.database_service = database_service
        self.scheduled_scan_manager = scheduled_scan_manager

        columns = QHBoxLayout()
        columns.setSpacing(18)
        form = self._build_form()
        form.setFixedWidth(360)
        columns.addWidget(form, 0, Qt.AlignmentFlag.AlignTop)
        columns.addWidget(self._build_table_card(), 1)
        self.content.addLayout(columns, 1)

    def _build_form(self) -> Card:
        card = Card("Nuova pianificazione", "Solo moduli passivi")
        self.schedule_domain_input = QLineEdit()
        self.schedule_domain_input.setPlaceholderText("example.com")
        card.body.addWidget(field("DOMINIO", self.schedule_domain_input))

        self.schedule_interval_combo = QComboBox()
        for caption, minutes in _INTERVALS:
            self.schedule_interval_combo.addItem(caption, minutes)
        self.schedule_interval_combo.setCurrentIndex(2)
        card.body.addWidget(field("FREQUENZA", self.schedule_interval_combo))

        card.body.addWidget(label("MODULI", "fieldLabel"))
        self.schedule_module_checks: dict[str, ToggleSwitch] = {}
        for module in PASSIVE_SCHEDULE_MODULES:
            row = QHBoxLayout()
            row.setSpacing(10)
            switch = ToggleSwitch(True)
            switch.setAccessibleName(module.title)
            self.schedule_module_checks[module.key] = switch
            row.addWidget(label(module.title, "moduleTitle"), 1)
            row.addWidget(switch)
            card.body.addLayout(row)

        self.create_schedule_button = icon_button("Crea pianificazione", "plus", "primaryButton")
        self.create_schedule_button.setMinimumHeight(40)
        self.create_schedule_button.clicked.connect(self.create_schedule)
        card.body.addSpacing(4)
        card.body.addWidget(self.create_schedule_button)
        card.body.addWidget(
            label(
                "Le scansioni partono solo mentre Domain Intelligence è aperto. "
                "Gli orari sono indicati nel fuso orario del computer.",
                "muted",
                wrap=True,
            )
        )
        return card

    def _build_table_card(self) -> Card:
        card = Card(
            "Pianificazioni attive", "Seleziona una riga per metterla in pausa o eliminarla"
        )
        self.refresh_schedules_button = icon_button("Aggiorna", "refresh")
        self.refresh_schedules_button.clicked.connect(self.load_schedules)
        card.add_action(self.refresh_schedules_button)
        self.toggle_schedule_button = icon_button("Pausa / Riprendi", "power")
        self.toggle_schedule_button.clicked.connect(self.toggle_selected_schedule)
        card.add_action(self.toggle_schedule_button)
        self.delete_schedule_button = icon_button("Elimina", "trash", "dangerButton")
        self.delete_schedule_button.clicked.connect(self.delete_selected_schedule)
        card.add_action(self.delete_schedule_button)

        self.schedules_table = DataTable(
            [
                "ID",
                "Nome",
                "Dominio",
                "Intervallo",
                "Stato",
                "Prossima esecuzione",
                "Ultima esecuzione",
                "Esecuzioni",
                "Errori",
            ]
        )
        self.schedules_table.setMinimumHeight(420)
        box = QVBoxLayout()
        box.addWidget(self.schedules_table)
        self.schedule_status_label = label("Nessuna pianificazione caricata.", "muted", wrap=True)
        box.addWidget(self.schedule_status_label)
        card.body.addLayout(box)
        return card

    # -------------------------------------------------------------- actions
    @staticmethod
    def _format_schedule_interval(minutes) -> str:
        """Format a schedule interval as minutes, hours, or days."""
        minutes = int(minutes)
        if minutes < 60:
            return f"Ogni {minutes} min"
        if minutes % 1440 == 0:
            return f"Ogni {minutes // 1440} g"
        if minutes % 60 == 0:
            return f"Ogni {minutes // 60} h"
        return f"Ogni {minutes} min"

    def create_schedule(self) -> None:
        """Validate the form and persist a new recurring passive scan."""
        if self.database_service is None:
            QMessageBox.warning(self, "Database non disponibile", "Il database non è disponibile.")
            return
        domain = self.schedule_domain_input.text().strip()
        selected_modules = [
            key for key, switch in self.schedule_module_checks.items() if switch.isChecked()
        ]
        if not selected_modules:
            QMessageBox.warning(self, "Moduli mancanti", "Seleziona almeno un modulo passivo.")
            return
        try:
            created = self.database_service.create_schedule(
                domain=domain,
                selected_modules=selected_modules,
                interval_minutes=self.schedule_interval_combo.currentData(),
            )
        except Exception as exc:
            QMessageBox.warning(self, "Impossibile creare la pianificazione", str(exc))
            return
        self.load_schedules()
        self.schedule_status_label.setText(
            f"Pianificazione #{created['id']} creata per {created['domain']}."
        )
        self.status_message.emit(f"Pianificazione creata per {created['domain']}.")
        if self.scheduled_scan_manager is not None:
            self.scheduled_scan_manager.resume()

    def _selected_schedule_id(self):
        row = self.schedules_table.currentRow()
        if row < 0:
            return None
        item = self.schedules_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def toggle_selected_schedule(self) -> None:
        """Pause or resume the selected schedule."""
        schedule_id = self._selected_schedule_id()
        if schedule_id is None:
            QMessageBox.information(self, "Selezione richiesta", "Seleziona una pianificazione.")
            return
        try:
            current = self.database_service.get_schedule(schedule_id)
            if current is None:
                self.load_schedules()
                return
            updated = self.database_service.set_schedule_enabled(
                schedule_id, not current["enabled"]
            )
        except Exception as exc:
            QMessageBox.warning(self, "Errore aggiornamento", str(exc))
            return
        self.load_schedules()
        state = "riattivata" if updated["enabled"] else "messa in pausa"
        self.schedule_status_label.setText(f"Pianificazione #{schedule_id} {state}.")
        if self.scheduled_scan_manager is not None and updated["enabled"]:
            self.scheduled_scan_manager.resume()

    def delete_selected_schedule(self) -> None:
        """Delete the selected schedule after confirmation."""
        schedule_id = self._selected_schedule_id()
        if schedule_id is None:
            QMessageBox.information(self, "Selezione richiesta", "Seleziona una pianificazione.")
            return
        answer = QMessageBox.question(
            self,
            "Conferma eliminazione",
            f"Vuoi eliminare definitivamente la pianificazione #{schedule_id}?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.database_service.delete_schedule(schedule_id)
        except Exception as exc:
            QMessageBox.warning(self, "Errore eliminazione", str(exc))
            return
        self.load_schedules()
        self.schedule_status_label.setText(f"Pianificazione #{schedule_id} eliminata.")

    def load_schedules(self) -> None:
        """Reload schedules with their next and last execution times."""
        if self.database_service is None:
            return
        try:
            schedules = self.database_service.get_schedules(include_disabled=True)
        except Exception as exc:
            self.schedule_status_label.setText(f"Errore caricamento pianificazioni: {exc}")
            return
        rows = []
        for schedule in schedules:
            enabled = schedule["enabled"]
            rows.append(
                [
                    Cell(str(schedule["id"]), "muted", data=schedule["id"]),
                    schedule.get("name") or "—",
                    Cell(schedule["domain"], bold=True),
                    self._format_schedule_interval(schedule["interval_minutes"]),
                    Cell("Attiva", "success") if enabled else Cell("In pausa", "warning"),
                    format_timestamp(schedule.get("next_run_at")) if enabled else "—",
                    format_timestamp(schedule.get("last_run_at"))
                    if schedule.get("last_run_at")
                    else "Mai",
                    schedule.get("run_count", 0),
                    Cell(str(schedule.get("failure_count", 0)), "danger")
                    if schedule.get("failure_count")
                    else "0",
                ]
            )
        self.schedules_table.set_rows(rows)
        active = sum(1 for schedule in schedules if schedule["enabled"])
        self.schedule_status_label.setText(
            f"{len(schedules)} pianificazioni registrate, {active} attive."
        )

    def on_scheduler_message(self, message: str) -> None:
        self.schedule_status_label.setText(str(message))

    def on_shown(self) -> None:
        self.load_schedules()

    def prefill_domain(self, domain: str) -> None:
        if domain and not self.schedule_domain_input.text().strip():
            self.schedule_domain_input.setText(domain)
