"""Main window: navigation shell that hosts the pages and coordinates scan workers."""

import logging

from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app_info import APP_NAME, COPYRIGHT, VERSION
from gui.pages import (
    HistoryPage,
    ResultsPage,
    ScanPage,
    SchedulesPage,
    ScreenshotsPage,
    SettingsPage,
)
from gui.pages.base import Page
from gui.presentation import scan_status
from gui.scan_worker import ScanWorker
from gui.theme.icons import logo_icon
from gui.widgets import Badge, Sidebar, label
from services.report_export_service import ReportExportService
from services.risk_scoring_service import RiskScoringService

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Compose the sidebar, header and pages, and run manual scans in a QThread.

    Pages own their widgets and page-specific actions. The window keeps the
    cross-page workflow: a scan requested on the scan page runs in a worker,
    its progress is shown on the scan page, the result is saved, shown on the
    results page and added to the history.
    """

    def __init__(self, scanner_engine=None, database_service=None, scheduled_scan_manager=None):
        super().__init__()
        self.scanner_engine = scanner_engine
        self.database_service = database_service
        self.scheduled_scan_manager = scheduled_scan_manager

        self.scan_thread: QThread | None = None
        self.scan_worker: ScanWorker | None = None
        self._close_requested = False

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(logo_icon())
        self.setMinimumSize(1180, 740)
        self.resize(1400, 880)

        self.scan_page = ScanPage()
        self.results_page = ResultsPage(RiskScoringService(), ReportExportService())
        self.history_page = HistoryPage(database_service)
        self.schedules_page = SchedulesPage(database_service, scheduled_scan_manager)
        self.screenshots_page = ScreenshotsPage(database_service)
        self.settings_page = SettingsPage()

        self._build_shell()
        self._connect_pages()

        self.history_page.load_history()
        self.schedules_page.load_schedules()
        self.screenshots_page.load_screenshot_history()
        self.navigate("scan")

        if self.scheduled_scan_manager is not None:
            self.scheduled_scan_manager.status_changed.connect(self.on_scheduled_status_changed)
            self.scheduled_scan_manager.schedule_completed.connect(self.on_scheduled_event)
            self.scheduled_scan_manager.schedule_failed.connect(self.on_scheduled_event)

    # ------------------------------------------------------------------ UI
    def _build_shell(self) -> None:
        root = QWidget()
        root.setObjectName("appRoot")
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.add_section("Analisi")
        self.pages: dict[str, Page] = {}
        for page in (self.scan_page, self.results_page, self.history_page):
            self._register(page)
        self.sidebar.add_section("Monitoraggio")
        for page in (self.schedules_page, self.screenshots_page):
            self._register(page)
        self.sidebar.add_section("Sistema")
        self._register(self.settings_page)
        self.sidebar.finish()
        self.sidebar.page_selected.connect(self.navigate)
        layout.addWidget(self.sidebar)

        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)

        header = QFrame()
        header.setObjectName("pageHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(28, 18, 28, 16)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.page_title = label("", "pageTitle")
        self.page_subtitle = label("", "pageSubtitle")
        titles.addWidget(self.page_title)
        titles.addWidget(self.page_subtitle)
        header_layout.addLayout(titles, 1)
        self.header_status = Badge("PRONTO", "success")
        header_layout.addWidget(self.header_status, 0, Qt.AlignmentFlag.AlignVCenter)
        column.addWidget(header)

        self.stack = QStackedWidget()
        self.stack.setObjectName("pages")
        for page in self.pages.values():
            self.stack.addWidget(page)
        column.addWidget(self.stack, 1)
        layout.addLayout(column, 1)
        self.setCentralWidget(root)

        status_bar = QStatusBar()
        status_bar.setSizeGripEnabled(False)
        self.status_text = label("Pronto.")
        status_bar.addWidget(self.status_text, 1)
        status_bar.addPermanentWidget(label(f"{COPYRIGHT}  ·  v{VERSION}"))
        self.setStatusBar(status_bar)

    def _register(self, page: Page) -> None:
        self.pages[page.key] = page
        self.sidebar.add_page(page.key, page.title, page.icon)
        page.status_message.connect(self.show_status)

    def _connect_pages(self) -> None:
        self.scan_page.start_requested.connect(self.start_scan)
        self.scan_page.cancel_requested.connect(self.cancel_scan)
        self.results_page.new_scan_requested.connect(lambda: self.navigate("scan"))
        self.screenshots_page.capture_finished.connect(self._complete_deferred_close)

    def navigate(self, key: str) -> None:
        """Show the page registered under ``key``."""
        page = self.pages[key]
        if page is self.schedules_page:
            self.schedules_page.prefill_domain(self.scan_page.domain_input.text().strip())
        self.stack.setCurrentWidget(page)
        self.sidebar.select(key)
        self.page_title.setText(page.title)
        self.page_subtitle.setText(page.subtitle)
        page.on_shown()

    def show_status(self, message: str) -> None:
        self.status_text.setText(message)

    def _set_header_state(self, text: str, tone: str) -> None:
        self.header_status.set_state(text, tone)

    # ----------------------------------------------------------------- scan
    def start_scan(self, domain, modules, image_path=None, comparison_image_path=None) -> None:
        """Run a validated scan request without blocking the Qt event loop."""
        if self.scanner_engine is None:
            QMessageBox.critical(self, "Errore", "Il motore di scansione non è disponibile.")
            return
        if self.scan_thread is not None and self.scan_thread.isRunning():
            return
        if self.scheduled_scan_manager is not None and self.scheduled_scan_manager.is_busy:
            QMessageBox.information(
                self,
                "Scansione in corso",
                "È in corso una scansione pianificata: attendi che termini.",
            )
            return
        if self.scheduled_scan_manager is not None:
            self.scheduled_scan_manager.pause()

        self.scan_page.set_running(domain, modules)
        self._set_header_state("SCANSIONE IN CORSO", "info")
        self.show_status(f"Scansione passiva di {domain} in corso…")

        self.scan_thread = QThread(self)
        self.scan_worker = ScanWorker(
            self.scanner_engine,
            domain,
            modules,
            image_path=image_path,
            comparison_image_path=comparison_image_path,
        )
        self.scan_worker.moveToThread(self.scan_thread)
        self.scan_thread.started.connect(self.scan_worker.run)
        self.scan_worker.module_started.connect(self.scan_page.mark_module_running)
        self.scan_worker.module_finished.connect(self.scan_page.mark_module_finished)
        self.scan_worker.completed.connect(self.on_scan_completed)
        self.scan_worker.failed.connect(self.on_scan_failed)
        self.scan_worker.completed.connect(self.scan_thread.quit)
        self.scan_worker.failed.connect(self.scan_thread.quit)
        self.scan_thread.finished.connect(self.scan_worker.deleteLater)
        self.scan_thread.finished.connect(self.on_scan_thread_finished)
        self.scan_thread.finished.connect(self._complete_deferred_close)
        self.scan_thread.finished.connect(self.scan_thread.deleteLater)
        self.scan_thread.start()

    def cancel_scan(self) -> None:
        if self.scan_worker is not None:
            self.scan_worker.cancel()
            self.show_status("Annullamento richiesto…")

    def on_scan_completed(self, result) -> None:
        """Save the result, update every view and open the results page."""
        self.scan_page.finish(result)
        status_text, tone = scan_status(result.status)
        self._set_header_state(status_text.upper(), tone)

        saved = True
        if self.database_service is not None:
            try:
                self.database_service.save_scan_result(result)
            except Exception as exc:
                logger.exception("Could not save scan %s", result.scan_id)
                saved = False
                self._set_header_state("ATTENZIONE", "warning")
                QMessageBox.warning(
                    self, "Salvataggio non riuscito", f"La scansione non è stata salvata:\n{exc}"
                )

        self.results_page.show_result(result)
        self.history_page.load_history()
        if result.status == "failed":
            self.show_status(f"Scansione non riuscita: {result.error or 'errore sconosciuto'}")
            return
        self.show_status(
            f"Scansione di {result.domain}: {status_text.lower()}"
            + (" e salvata." if saved and self.database_service is not None else ".")
        )
        self.navigate("results")

    def on_scan_failed(self, error: str) -> None:
        """Report an error raised before or outside the engine."""
        logger.error("Scan worker failed: %s", error)
        self.scan_page.fail(error)
        self._set_header_state("ERRORE", "danger")
        self.show_status("Scansione non completata.")
        QMessageBox.warning(self, "Errore di scansione", error)

    def on_scan_thread_finished(self) -> None:
        """Release worker references and let scheduled scans continue."""
        self.scan_thread = None
        self.scan_worker = None
        if self.scheduled_scan_manager is not None:
            self.scheduled_scan_manager.resume()

    # ----------------------------------------------------------- scheduler
    def on_scheduled_status_changed(self, message) -> None:
        self.schedules_page.on_scheduler_message(str(message))
        self.show_status(str(message))

    def on_scheduled_event(self, payload) -> None:
        self.schedules_page.load_schedules()
        self.history_page.load_history()
        domain = payload.get("domain", "dominio")
        if payload.get("error"):
            message = f"Scansione pianificata per {domain} con errore: {payload['error']}"
        else:
            message = f"Scansione pianificata completata per {domain}."
        self.schedules_page.on_scheduler_message(message)
        self.show_status(message)

    # ------------------------------------------------------------- closing
    def _busy(self) -> bool:
        scanning = self.scan_thread is not None and self.scan_thread.isRunning()
        return scanning or self.screenshots_page.is_busy()

    def closeEvent(self, event) -> None:
        """Defer closing while a scan or screenshot worker is still running."""
        if self._busy():
            self._close_requested = True
            self.setEnabled(False)
            self.cancel_scan()
            self.show_status("Chiusura in corso: attendo il termine delle operazioni attive…")
            event.ignore()
            return
        event.accept()

    def _complete_deferred_close(self) -> None:
        """Finish a previously requested close once every worker has stopped."""
        if self._close_requested and not self._busy():
            self._close_requested = False
            self.close()
