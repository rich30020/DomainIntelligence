"""Screenshot page: authorised capture, visual comparison and capture history."""

from urllib.parse import urlsplit

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from app_paths import get_writable_dir
from gui.pages.base import Page
from gui.presentation import format_timestamp
from gui.widgets import Banner, Card, Cell, DataTable, field, icon_button, label
from modules.screenshot_visual_analyzer import ScreenshotVisualAnalyzer
from services.screenshot_service import capture_authorised_site

_IMAGE_FILTER = "Immagini (*.png *.jpg *.jpeg *.bmp *.webp)"


class ScreenshotCaptureWorker(QObject):
    """Capture one authorized website screenshot outside the GUI thread."""

    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, url, authorised_host, output_dir):
        super().__init__()
        self.url = url
        self.authorised_host = authorised_host
        self.output_dir = output_dir

    def run(self):
        """Run the capture service and emit either a result or an error."""
        try:
            result = capture_authorised_site(self.url, {self.authorised_host}, self.output_dir)
            self.completed.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class ScreenshotsPage(Page):
    """Captures screenshots of authorised sites and compares them with a reference."""

    key = "screenshots"
    title = "Screenshot"
    subtitle = "Acquisizione autorizzata e confronto visivo con un riferimento"
    icon = "camera"

    # Emitted when a capture thread ends, so the window can finish a deferred close.
    capture_finished = Signal()

    def __init__(self, database_service=None, parent: QWidget | None = None):
        super().__init__(parent)
        self.database_service = database_service
        self.screenshot_reference_path: str | None = None
        self.last_screenshot_result = None
        self.last_screenshot_record_id = None
        self.screenshot_thread: QThread | None = None
        self.screenshot_worker: ScreenshotCaptureWorker | None = None

        self.content.addWidget(
            Banner(
                "Usa questa funzione solo per siti che controlli o per cui hai un'autorizzazione "
                "esplicita. Il browser isolato non effettua login, non invia form e blocca le "
                "richieste verso host non autorizzati."
            )
        )
        top = QHBoxLayout()
        top.setSpacing(18)
        top.addWidget(self._build_capture_card(), 1)
        top.addWidget(self._build_compare_card(), 1)
        self.content.addLayout(top)
        self.content.addWidget(self._build_previews_card())
        self.content.addWidget(self._build_history_card())

    # ------------------------------------------------------------------ UI
    def _build_capture_card(self) -> Card:
        card = Card("Acquisizione", "Il sito viene aperto in un browser Chromium isolato")
        self.screenshot_url_input = QLineEdit()
        self.screenshot_url_input.setPlaceholderText("https://tuo-dominio.example")
        card.body.addWidget(field("URL HTTPS", self.screenshot_url_input))
        self.screenshot_authorised_host_input = QLineEdit()
        self.screenshot_authorised_host_input.setPlaceholderText("tuo-dominio.example")
        card.body.addWidget(
            field("HOST AUTORIZZATO (CORRISPONDENZA ESATTA)", self.screenshot_authorised_host_input)
        )
        self.screenshot_authorisation_check = QCheckBox(
            "Confermo di controllare questo dominio o di avere un'autorizzazione esplicita"
        )
        card.body.addWidget(self.screenshot_authorisation_check)
        self.capture_screenshot_button = icon_button(
            "Acquisisci screenshot", "camera", "primaryButton"
        )
        self.capture_screenshot_button.setMinimumHeight(40)
        self.capture_screenshot_button.clicked.connect(self.start_screenshot_capture)
        card.body.addWidget(self.capture_screenshot_button)
        return card

    def _build_compare_card(self) -> Card:
        card = Card(
            "Confronto visivo", "Impronta percettiva (pHash) tra riferimento e acquisizione"
        )
        row = QHBoxLayout()
        row.setSpacing(10)
        self.screenshot_reference_button = icon_button("Scegli riferimento", "folder")
        self.screenshot_reference_button.clicked.connect(self.select_screenshot_reference)
        row.addWidget(self.screenshot_reference_button)
        self.compare_screenshots_button = icon_button("Confronta", "compare", "primaryButton")
        self.compare_screenshots_button.clicked.connect(self.compare_screenshots)
        self.compare_screenshots_button.setEnabled(False)
        row.addWidget(self.compare_screenshots_button)
        row.addStretch()
        card.body.addLayout(row)
        self.screenshot_reference_label = label(
            "Nessun riferimento selezionato", "muted", wrap=True
        )
        card.body.addWidget(self.screenshot_reference_label)
        self.screenshot_status_label = label("In attesa di acquisizione.", "bodyText", wrap=True)
        self.screenshot_status_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        card.body.addWidget(self.screenshot_status_label)
        card.body.addStretch()
        return card

    def _build_previews_card(self) -> Card:
        card = Card("Anteprima")
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        self.screenshot_reference_preview = self._preview("Nessun riferimento")
        self.screenshot_preview = self._preview("Nessuna acquisizione")
        grid.addWidget(label("RIFERIMENTO", "fieldLabel"), 0, 0)
        grid.addWidget(label("ACQUISITO", "fieldLabel"), 0, 1)
        grid.addWidget(self.screenshot_reference_preview, 1, 0)
        grid.addWidget(self.screenshot_preview, 1, 1)
        card.body.addLayout(grid)
        return card

    @staticmethod
    def _preview(text: str) -> QLabel:
        preview = QLabel(text)
        preview.setObjectName("preview")
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setMinimumHeight(260)
        return preview

    def _build_history_card(self) -> Card:
        card = Card("Storico acquisizioni", "Doppio clic per riaprire uno screenshot")
        self.screenshot_history_table = DataTable(
            ["ID", "Dominio", "URL", "Titolo", "Acquisito", "Somiglianza", "Valutazione"]
        )
        self.screenshot_history_table.cellDoubleClicked.connect(self.open_screenshot_history_record)
        box = QVBoxLayout()
        box.addWidget(self.screenshot_history_table)
        card.body.addLayout(box)
        return card

    # -------------------------------------------------------------- capture
    def is_busy(self) -> bool:
        return self.screenshot_thread is not None and self.screenshot_thread.isRunning()

    def start_screenshot_capture(self) -> None:
        """Validate authorization inputs and launch the screenshot worker."""
        url = self.screenshot_url_input.text().strip()
        authorised_host = self.screenshot_authorised_host_input.text().strip().lower().rstrip(".")
        if not url or not authorised_host:
            QMessageBox.warning(self, "Dati mancanti", "Inserisci URL HTTPS e host autorizzato.")
            return
        if not self.screenshot_authorisation_check.isChecked():
            QMessageBox.warning(
                self,
                "Autorizzazione richiesta",
                "Conferma di controllare il dominio o di avere un'autorizzazione esplicita.",
            )
            return
        parsed = urlsplit(url)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            QMessageBox.warning(self, "URL non valido", "Inserisci un URL HTTPS completo.")
            return
        if parsed.hostname.rstrip(".").encode("idna").decode("ascii").lower() != authorised_host:
            QMessageBox.warning(
                self,
                "Host non corrispondente",
                "L'host dell'URL deve corrispondere esattamente all'host autorizzato.",
            )
            return
        if self.is_busy():
            return

        self.capture_screenshot_button.setEnabled(False)
        self.screenshot_status_label.setText("Acquisizione in corso nel browser isolato…")
        self.screenshot_preview.setText("Acquisizione in corso…")

        self.screenshot_thread = QThread(self)
        self.screenshot_worker = ScreenshotCaptureWorker(
            url, authorised_host, get_writable_dir("screenshots")
        )
        self.screenshot_worker.moveToThread(self.screenshot_thread)
        self.screenshot_thread.started.connect(self.screenshot_worker.run)
        self.screenshot_worker.completed.connect(self.on_screenshot_captured)
        self.screenshot_worker.failed.connect(self.on_screenshot_failed)
        self.screenshot_worker.completed.connect(self.screenshot_thread.quit)
        self.screenshot_worker.failed.connect(self.screenshot_thread.quit)
        self.screenshot_thread.finished.connect(self.screenshot_worker.deleteLater)
        self.screenshot_thread.finished.connect(self.on_screenshot_thread_finished)
        self.screenshot_thread.finished.connect(self.screenshot_thread.deleteLater)
        self.screenshot_thread.start()

    def on_screenshot_captured(self, result) -> None:
        """Display and persist metadata for a successfully captured screenshot."""
        self.last_screenshot_result = result
        self._show_pixmap(
            self.screenshot_preview, result.screenshot_path, "Anteprima non disponibile"
        )
        self.screenshot_status_label.setText(
            f"Acquisito {result.hostname} — {result.title or 'senza titolo'} "
            f"({result.page_width} × {result.page_height} px)\nFile: {result.screenshot_path}"
        )
        self.compare_screenshots_button.setEnabled(bool(self.screenshot_reference_path))
        self.status_message.emit(f"Screenshot acquisito: {result.hostname}")
        if self.database_service is not None:
            try:
                saved = self.database_service.save_screenshot_record(result)
                self.last_screenshot_record_id = saved.get("id")
                self.load_screenshot_history()
            except Exception as exc:
                self.screenshot_status_label.setText(
                    self.screenshot_status_label.text() + f"\nStorico non salvato: {exc}"
                )

    def on_screenshot_failed(self, error: str) -> None:
        self.screenshot_status_label.setText(f"Acquisizione non riuscita: {error}")
        self.screenshot_preview.setText("Screenshot non disponibile")
        QMessageBox.warning(self, "Screenshot non riuscito", error)

    def on_screenshot_thread_finished(self) -> None:
        self.capture_screenshot_button.setEnabled(True)
        self.screenshot_thread = None
        self.screenshot_worker = None
        self.capture_finished.emit()

    # ----------------------------------------------------------- comparison
    def select_screenshot_reference(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Seleziona screenshot di riferimento", "", _IMAGE_FILTER
        )
        if not path:
            return
        self.screenshot_reference_path = path
        self.screenshot_reference_label.setText(path)
        self._show_pixmap(self.screenshot_reference_preview, path, "Anteprima non disponibile")
        self.compare_screenshots_button.setEnabled(self.last_screenshot_result is not None)

    def compare_screenshots(self) -> None:
        """Compare the latest capture with the selected reference image."""
        if self.last_screenshot_result is None or not self.screenshot_reference_path:
            QMessageBox.information(
                self,
                "Confronto non disponibile",
                "Acquisisci uno screenshot e seleziona un riferimento.",
            )
            return
        try:
            comparison = ScreenshotVisualAnalyzer().compare(
                self.screenshot_reference_path, self.last_screenshot_result.screenshot_path
            )
        except Exception as exc:
            QMessageBox.warning(self, "Errore confronto", str(exc))
            return
        self.screenshot_status_label.setText(
            f"Somiglianza visiva: {comparison.similarity_percent}%\n"
            f"Distanza pHash: {comparison.phash_distance}\n"
            f"Valutazione: {comparison.assessment}\n\n{comparison.disclaimer}"
        )
        if self.database_service is not None and self.last_screenshot_record_id is not None:
            try:
                self.database_service.update_screenshot_comparison(
                    self.last_screenshot_record_id,
                    {
                        "reference_path": comparison.reference_path,
                        "similarity_percent": comparison.similarity_percent,
                        "phash_distance": comparison.phash_distance,
                        "assessment": comparison.assessment,
                    },
                )
                self.load_screenshot_history()
            except Exception as exc:
                QMessageBox.warning(self, "Errore salvataggio confronto", str(exc))

    # -------------------------------------------------------------- history
    def load_screenshot_history(self) -> None:
        if self.database_service is None:
            return
        try:
            records = self.database_service.get_screenshot_history()
        except Exception as exc:
            self.screenshot_status_label.setText(f"Errore storico screenshot: {exc}")
            return
        rows = []
        for record in records:
            similarity = record.get("similarity_percent")
            rows.append(
                [
                    Cell(str(record["id"]), "muted", data=record["id"]),
                    Cell(record["domain"], bold=True),
                    record.get("url") or "—",
                    record.get("page_title") or "—",
                    format_timestamp(record.get("captured_at")),
                    f"{similarity}%" if similarity is not None else "—",
                    record.get("assessment") or Cell("Non confrontato", "muted"),
                ]
            )
        self.screenshot_history_table.set_rows(rows)

    def open_screenshot_history_record(self, row: int, column: int = 0) -> None:
        """Load a stored screenshot and its reference into the previews."""
        if self.database_service is None:
            return
        id_item = self.screenshot_history_table.item(row, 0)
        if id_item is None:
            return
        try:
            record = self.database_service.get_screenshot_record(
                id_item.data(Qt.ItemDataRole.UserRole)
            )
        except Exception as exc:
            QMessageBox.warning(self, "Storico screenshot", str(exc))
            return
        if not record:
            return
        self._show_pixmap(
            self.screenshot_preview,
            record.get("screenshot_path"),
            "File screenshot non disponibile",
        )
        self._show_pixmap(
            self.screenshot_reference_preview,
            record.get("comparison_reference"),
            "Nessun riferimento salvato",
        )
        similarity = record.get("similarity_percent")
        distance = record.get("phash_distance")
        self.screenshot_status_label.setText(
            f"Storico #{record['id']} — {record['domain']}\n"
            f"URL: {record.get('url') or '—'}\n"
            f"Titolo: {record.get('page_title') or '—'}\n"
            f"Acquisito: {format_timestamp(record.get('captured_at'))}\n"
            f"Somiglianza: {f'{similarity}%' if similarity is not None else 'non calcolata'}\n"
            f"Distanza pHash: {distance if distance is not None else '—'}\n"
            f"Valutazione: {record.get('assessment') or 'non confrontato'}\n"
            "La somiglianza è un indicatore tecnico, non una prova di clonazione o frode."
        )

    @staticmethod
    def _show_pixmap(target: QLabel, path: str | None, fallback: str) -> None:
        pixmap = QPixmap(path or "")
        if pixmap.isNull():
            target.setPixmap(QPixmap())
            target.setText(fallback)
            return
        target.setPixmap(
            pixmap.scaled(
                target.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def on_shown(self) -> None:
        self.load_screenshot_history()
