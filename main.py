"""Application entry point wiring the GUI, modules, and shared services."""

import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app_info import APP_ID, APP_NAME, AUTHOR, VERSION
from app_logging import configure_logging
from app_paths import resource_path
from core import ScannerEngine
from gui.main_window import MainWindow
from gui.theme import apply_theme, saved_theme_name
from gui.theme.icons import logo_icon
from modules import (
    DomainScanner,
    ImageHashAnalyzer,
    ImageSimilarityAnalyzer,
    LogoDetector,
    SimilarDomainAnalyzer,
    SubdomainFinder,
    ThreatIntelAnalyzer,
    WebsiteCloneAnalyzer,
)
from services import DatabaseService
from services.scheduled_scan_manager import ScheduledScanManager
from services.threat_intel_store import ThreatIntelStore

logger = logging.getLogger(__name__)


def create_scanner_engine(threat_intel_store: ThreatIntelStore) -> ScannerEngine:
    """Create the scanner and register the modules exposed by the GUI."""
    engine = ScannerEngine()

    engine.register_module(DomainScanner())
    engine.register_module(SubdomainFinder())
    engine.register_module(SimilarDomainAnalyzer())
    engine.register_module(WebsiteCloneAnalyzer())
    engine.register_module(ThreatIntelAnalyzer(store=threat_intel_store))
    engine.register_module(ImageHashAnalyzer())
    engine.register_module(ImageSimilarityAnalyzer())
    engine.register_module(LogoDetector())

    return engine


def main() -> None:
    """Initialize the desktop application and coordinate service shutdown."""
    log_file = configure_logging()
    logger.info("%s %s starting (log file: %s)", APP_NAME, VERSION, log_file)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(AUTHOR)
    app.setDesktopFileName(APP_ID)
    app.setWindowIcon(logo_icon())
    apply_theme(saved_theme_name(), app, persist=False)

    # Load the bundled sample feed when available. A missing local feed should
    # not prevent the desktop application from starting.
    threat_intel_store = ThreatIntelStore()
    feed_path = resource_path(Path("data") / "threat_intel" / "sample_iocs.csv")

    if feed_path.exists():
        import_result = threat_intel_store.import_csv(str(feed_path))
        logger.info(
            "IOC feed loaded: %s imported, %s rejected",
            import_result.get("imported"),
            import_result.get("rejected"),
        )
    else:
        logger.warning("Sample IOC feed not found: %s", feed_path)

    scanner_engine = create_scanner_engine(threat_intel_store)
    database_service = DatabaseService()

    # Manual and scheduled scans share the same engine and database service,
    # keeping module registration and persistence behavior consistent.
    scheduled_scan_manager = ScheduledScanManager(
        scanner_engine=scanner_engine,
        database_service=database_service,
        check_interval_ms=15000,
    )

    window = MainWindow(
        scanner_engine=scanner_engine,
        database_service=database_service,
        scheduled_scan_manager=scheduled_scan_manager,
    )

    # Stop the scheduler before closing SQLite. The manager stops its timer
    # and waits for an active scheduled scan before the database is closed.
    app.aboutToQuit.connect(scheduled_scan_manager.shutdown)
    app.aboutToQuit.connect(database_service.close)

    scheduled_scan_manager.start()
    window.show()

    exit_code = app.exec()
    logger.info("%s closed with exit code %s", APP_NAME, exit_code)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
