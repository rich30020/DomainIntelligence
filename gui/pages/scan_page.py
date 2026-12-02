"""New-scan page: target domain, module selection, local images and live progress."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from core.scanner_engine import ScannerEngine
from gui.pages.base import Page
from gui.presentation import MODULES, MODULES_BY_KEY, module_title, scan_status
from gui.theme import bind_icon
from gui.widgets import Badge, Card, ModuleCard, icon_button, label

_IMAGE_FILTER = "Immagini (*.png *.jpg *.jpeg *.bmp *.webp)"

# Module state -> (icon, colour role, caption)
_STEP_STATES = {
    "pending": ("pending", "text_muted", "In attesa"),
    "running": ("running", "info", "In esecuzione…"),
    "done": ("check_circle", "success", "Completato"),
    "error": ("x_circle", "danger", "Errore"),
    "skipped": ("minus_circle", "warning", "Non eseguito"),
}


class _StepRow(QFrame):
    """One module line in the progress panel."""

    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("stepRow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 9, 2, 9)
        layout.setSpacing(10)
        self.icon = QLabel()
        self.icon.setFixedSize(18, 18)
        layout.addWidget(self.icon)
        layout.addWidget(label(title, "stepName"), 1)
        self.state = label("", "stepState")
        layout.addWidget(self.state)
        self.set_state("pending")

    def set_state(self, state: str, caption: str | None = None) -> None:
        icon_name, role, default_caption = _STEP_STATES[state]
        bind_icon(self.icon, icon_name, role=role, size=18)
        self.state.setText(caption or default_caption)
        self.state_key = state


class ScanPage(Page):
    """Collects the scan request and shows module-by-module progress."""

    key = "scan"
    title = "Nuova scansione"
    subtitle = "Analizza un dominio con raccolta passiva da fonti pubbliche"
    icon = "radar"

    start_requested = Signal(str, list, object, object)  # domain, modules, image, comparison
    cancel_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.image_path: str | None = None
        self.comparison_image_path: str | None = None
        self.module_cards: dict[str, ModuleCard] = {}
        self._steps: dict[str, _StepRow] = {}
        self._running = False

        columns = QHBoxLayout()
        columns.setSpacing(18)
        left = QVBoxLayout()
        left.setSpacing(18)
        columns.addLayout(left, 1)

        left.addWidget(self._build_target_card())
        left.addWidget(self._build_modules_card())
        self.images_card = self._build_images_card()
        left.addWidget(self.images_card)
        left.addStretch()

        self.progress_card = self._build_progress_card()
        self.progress_card.setFixedWidth(340)
        columns.addWidget(self.progress_card, 0, Qt.AlignmentFlag.AlignTop)

        self.content.addLayout(columns)
        self._refresh_selection()

    # ------------------------------------------------------------------ UI
    def _build_target_card(self) -> Card:
        card = Card(
            "Dominio da analizzare",
            "Inserisci un dominio registrato, ad esempio example.com",
        )
        row = QHBoxLayout()
        row.setSpacing(10)
        self.domain_input = QLineEdit()
        self.domain_input.setObjectName("heroInput")
        self.domain_input.setPlaceholderText("example.com")
        self.domain_input.setClearButtonEnabled(True)
        globe = self.domain_input.addAction(QIcon(), QLineEdit.ActionPosition.LeadingPosition)
        bind_icon(globe, "globe", role="text_muted", size=18)
        self.domain_input.returnPressed.connect(self.request_scan)
        self.domain_input.textChanged.connect(lambda: self.error_label.hide())
        row.addWidget(self.domain_input, 1)

        self.scan_button = icon_button("Avvia analisi", "play", "primaryButton")
        self.scan_button.setMinimumHeight(46)
        self.scan_button.clicked.connect(self.request_scan)
        row.addWidget(self.scan_button)
        card.body.addLayout(row)

        self.error_label = label("", "errorText", wrap=True)
        self.error_label.hide()
        card.body.addWidget(self.error_label)

        hint = QHBoxLayout()
        hint.setSpacing(8)
        shield = QLabel()
        bind_icon(shield, "shield_check", role="accent", size=16)
        hint.addWidget(shield)
        hint.addWidget(
            label(
                "Raccolta passiva: il dominio non viene contattato direttamente. "
                "Le fonti pubbliche possono essere incomplete o soggette a limiti.",
                "muted",
                wrap=True,
            ),
            1,
        )
        card.body.addLayout(hint)
        return card

    def _build_modules_card(self) -> Card:
        card = Card("Moduli di analisi", "Attiva solo i controlli che ti servono")
        select_all = icon_button("Solo analisi dominio", None, "ghostButton")
        select_all.clicked.connect(self._select_domain_modules)
        card.add_action(select_all)

        for group, caption in (("domain", "ANALISI DEL DOMINIO"), ("images", "IMMAGINI LOCALI")):
            card.body.addWidget(label(caption, "navSection"))
            grid = QGridLayout()
            grid.setHorizontalSpacing(12)
            grid.setVerticalSpacing(12)
            modules = [module for module in MODULES if module.group == group]
            for index, module in enumerate(modules):
                module_card = ModuleCard(
                    module.key, module.title, module.description, module.icon, module.default
                )
                module_card.toggled.connect(self._refresh_selection)
                self.module_cards[module.key] = module_card
                grid.addWidget(module_card, index // 2, index % 2)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 1)
            card.body.addLayout(grid)
        return card

    def _build_images_card(self) -> Card:
        card = Card(
            "Immagini da analizzare",
            "I file restano sul computer: vengono letti localmente e mai caricati online.",
        )
        self.image_select_button, self.image_path_label = self._file_row(
            card, "Prima immagine", self.select_image
        )
        self.comparison_image_button, self.comparison_image_label = self._file_row(
            card, "Seconda immagine (confronto)", self.select_comparison_image
        )
        return card

    def _file_row(self, card: Card, caption: str, handler) -> tuple:
        row = QHBoxLayout()
        row.setSpacing(10)
        button = icon_button(caption, "folder")
        button.setMinimumWidth(230)
        button.clicked.connect(handler)
        path = label("Nessun file selezionato", "muted")
        path.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        row.addWidget(button)
        row.addWidget(path, 1)
        card.body.addLayout(row)
        return button, path

    def _build_progress_card(self) -> Card:
        card = Card("Avanzamento")
        self.state_badge = Badge("PRONTO", "neutral")
        card.add_action(self.state_badge)

        self.status_label = label("Seleziona i moduli e avvia l'analisi.", "bodyText", wrap=True)
        card.body.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        card.body.addWidget(self.progress_bar)

        self._steps_box = QVBoxLayout()
        self._steps_box.setSpacing(0)
        card.body.addLayout(self._steps_box)

        self.cancel_button = icon_button("Annulla scansione", "stop", "dangerButton")
        self.cancel_button.clicked.connect(self._on_cancel)
        self.cancel_button.hide()
        card.body.addWidget(self.cancel_button)
        return card

    # ------------------------------------------------------------ selection
    def selected_modules(self) -> list[str]:
        """Module keys selected by the user, in catalogue order."""
        return [key for key, card in self.module_cards.items() if card.isChecked()]

    def _select_domain_modules(self) -> None:
        for module in MODULES:
            self.module_cards[module.key].setChecked(module.group == "domain")

    def _refresh_selection(self, *_args) -> None:
        selected = self.selected_modules()
        needs_image = any(MODULES_BY_KEY[key].needs_image for key in selected)
        needs_comparison = any(MODULES_BY_KEY[key].needs_comparison_image for key in selected)
        self.images_card.setVisible(needs_image)
        self.comparison_image_button.setEnabled(needs_comparison)
        if not self._running:
            self._rebuild_steps(selected)
            count = len(selected)
            self.status_label.setText(
                f"{count} moduli selezionati. Premi Avvia analisi per iniziare."
                if count
                else "Seleziona almeno un modulo da eseguire."
            )

    def _rebuild_steps(self, keys: list[str]) -> None:
        while self._steps_box.count():
            widget = self._steps_box.takeAt(0).widget()
            if widget is not None:
                # Detach immediately: deleteLater() only runs on the next event loop pass.
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self._steps = {}
        for key in keys:
            row = _StepRow(module_title(key))
            self._steps[key] = row
            self._steps_box.addWidget(row)

    def select_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleziona la prima immagine", "", _IMAGE_FILTER
        )
        if path:
            self.image_path = path
            self.image_path_label.setText(Path(path).name)
            self.image_path_label.setToolTip(path)

    def select_comparison_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleziona la seconda immagine", "", _IMAGE_FILTER
        )
        if path:
            self.comparison_image_path = path
            self.comparison_image_label.setText(Path(path).name)
            self.comparison_image_label.setToolTip(path)

    # ----------------------------------------------------------- validation
    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()
        self.domain_input.setFocus()

    def validate(self) -> str | None:
        """Return the normalized domain, or show an inline error and return None."""
        domain = self.domain_input.text().strip().lower().rstrip(".")
        if not domain:
            self.show_error("Inserisci un dominio prima di continuare.")
            return None
        if not ScannerEngine.validate_domain(domain):
            self.show_error("Il formato del dominio non è valido (esempio: example.com).")
            return None
        selected = self.selected_modules()
        if not selected:
            self.show_error("Seleziona almeno un modulo da eseguire.")
            return None
        if any(MODULES_BY_KEY[key].needs_image for key in selected) and not self.image_path:
            self.show_error("Hai selezionato un modulo immagini: scegli la prima immagine.")
            return None
        if (
            any(MODULES_BY_KEY[key].needs_comparison_image for key in selected)
            and not self.comparison_image_path
        ):
            self.show_error("Per il confronto tra immagini scegli anche la seconda immagine.")
            return None
        self.error_label.hide()
        return domain

    def request_scan(self) -> None:
        if self._running:
            return
        domain = self.validate()
        if domain:
            self.start_requested.emit(
                domain, self.selected_modules(), self.image_path, self.comparison_image_path
            )

    # ------------------------------------------------------------- progress
    def set_running(self, domain: str, modules: list[str]) -> None:
        self._running = True
        self._rebuild_steps(modules)
        self.progress_bar.setRange(0, max(1, len(modules)))
        self.progress_bar.setValue(0)
        self.state_badge.set_state("IN CORSO", "info")
        self.status_label.setText(f"Analisi di {domain} in corso…")
        self.scan_button.setEnabled(False)
        self.domain_input.setEnabled(False)
        for card in self.module_cards.values():
            card.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.cancel_button.show()

    def mark_module_running(self, key: str) -> None:
        if key in self._steps:
            self._steps[key].set_state("running")

    def mark_module_finished(self, key: str, success: bool) -> None:
        if key in self._steps:
            self._steps[key].set_state("done" if success else "error")
        done = sum(1 for row in self._steps.values() if row.state_key in ("done", "error"))
        self.progress_bar.setValue(done)

    def finish(self, result) -> None:
        """Reconcile every module row with the final result and unlock the form."""
        by_key = {item.module_name: item for item in getattr(result, "results", []) or []}
        for key, row in self._steps.items():
            item = by_key.get(key)
            if item is None:
                row.set_state("skipped", "Annullato" if result.status == "cancelled" else None)
            elif item.success:
                row.set_state("done")
            else:
                row.set_state("error", _short(item.error) or "Errore")
        self.progress_bar.setValue(self.progress_bar.maximum())

        text, tone = scan_status(result.status)
        self.state_badge.set_state(text.upper(), tone)
        if result.status == "failed":
            self.status_label.setText(result.error or "La scansione non è stata completata.")
        elif result.status == "cancelled":
            self.status_label.setText(
                "Scansione annullata. I risultati parziali sono stati salvati."
            )
        else:
            failed = sum(1 for item in by_key.values() if not item.success)
            self.status_label.setText(
                "Scansione completata."
                if not failed
                else f"Scansione completata con {failed} moduli non riusciti."
            )
        self._unlock()

    def fail(self, message: str) -> None:
        for row in self._steps.values():
            if row.state_key in ("pending", "running"):
                row.set_state("skipped")
        self.state_badge.set_state("ERRORE", "danger")
        self.status_label.setText(message)
        self._unlock()

    def _on_cancel(self) -> None:
        self.cancel_button.setEnabled(False)
        self.status_label.setText("Annullamento in corso: attendo la fine del modulo attivo…")
        self.cancel_requested.emit()

    def _unlock(self) -> None:
        self._running = False
        self.scan_button.setEnabled(True)
        self.domain_input.setEnabled(True)
        for card in self.module_cards.values():
            card.setEnabled(True)
        self.cancel_button.hide()


def _short(text: str | None, limit: int = 38) -> str:
    if not text:
        return ""
    return text if len(text) <= limit else text[: limit - 1] + "…"
