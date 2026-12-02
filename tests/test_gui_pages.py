"""Tests for the redesigned interface: navigation, scan form, results and theme."""

import pytest
from PySide6.QtWidgets import QApplication, QLabel

from app_info import AUTHOR
from core import ModuleResult, ScanResult
from gui.main_window import MainWindow
from gui.pages import ResultsPage, ScanPage
from gui.theme import DARK, LIGHT, apply_theme, current


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app):
    instance = MainWindow()
    yield instance
    instance.close()
    instance.deleteLater()


def _sample_result(status="completed"):
    return ScanResult(
        scan_id="scan-1",
        domain="example.com",
        status=status,
        started_at="2026-12-02T08:00:00+00:00",
        completed_at="2026-12-02T08:01:05+00:00",
        results=[
            ModuleResult(
                "subdomain_finder",
                True,
                {
                    "total_discovered": 2,
                    "subdomains": [
                        {"hostname": "api.example.com", "status": "resolved", "sources": ["crtsh"]},
                        {"hostname": "old.example.com", "status": "unresolved", "sources": []},
                    ],
                    "sources": [{"source": "otx", "success": False, "error": "timeout"}],
                },
            ),
            ModuleResult("threat_intel_analyzer", False, {}, error="feed non disponibile"),
        ],
    )


def test_sidebar_lists_every_page_and_navigation_updates_header(window):
    assert window.sidebar.page_keys() == [
        "scan",
        "results",
        "history",
        "schedules",
        "screenshots",
        "settings",
    ]
    window.navigate("history")
    assert window.stack.currentWidget() is window.history_page
    assert window.page_title.text() == "Cronologia"
    assert window.sidebar.button("history").isChecked()


def test_author_is_credited_in_sidebar_and_status_bar(window):
    texts = [label.text() for label in window.findChildren(QLabel)]
    assert AUTHOR in texts
    assert any(AUTHOR in text and "©" in text for text in texts)


def test_scan_page_rejects_invalid_domain_without_emitting(app):
    page = ScanPage()
    requests = []
    page.start_requested.connect(lambda *args: requests.append(args))
    page.domain_input.setText("not a domain")
    page.request_scan()
    assert requests == []
    assert page.error_label.isVisibleTo(page)
    assert "formato" in page.error_label.text()


def test_scan_page_requires_an_image_for_image_modules(app):
    page = ScanPage()
    requests = []
    page.start_requested.connect(lambda *args: requests.append(args))
    page.domain_input.setText("example.com")
    page.module_cards["image_hash_analyzer"].setChecked(True)
    assert page.images_card.isVisibleTo(page)
    page.request_scan()
    assert requests == []
    assert "immagine" in page.error_label.text()


def test_scan_page_emits_normalized_request(app):
    page = ScanPage()
    requests = []
    page.start_requested.connect(lambda *args: requests.append(args))
    page.domain_input.setText("  Example.COM. ")
    page.request_scan()
    assert requests == [
        (
            "example.com",
            [
                "domain_scanner",
                "subdomain_finder",
                "similar_domain_analyzer",
                "threat_intel_analyzer",
            ],
            None,
            None,
        )
    ]


def test_scan_page_progress_reconciles_with_final_result(app):
    page = ScanPage()
    modules = ["subdomain_finder", "threat_intel_analyzer", "domain_scanner"]
    page.set_running("example.com", modules)
    assert not page.scan_button.isEnabled()
    page.mark_module_running("subdomain_finder")
    page.mark_module_finished("subdomain_finder", True)
    assert page.progress_bar.value() == 1

    page.finish(_sample_result(status="cancelled"))
    states = {key: row.state_key for key, row in page._steps.items()}
    assert states == {
        "subdomain_finder": "done",
        "threat_intel_analyzer": "error",
        "domain_scanner": "skipped",
    }
    assert page.scan_button.isEnabled()


def test_results_page_populates_metrics_and_tables(app):
    page = ResultsPage()
    page.show_result(_sample_result())
    assert page.export_pdf_button.isEnabled()
    assert page.metrics["modules"].value.text() == "1/2"
    assert page.metrics["subdomains"].value.text() == "2"
    assert page.subdomains_view.table.rowCount() == 2
    assert page.subdomains_view.table.item(0, 1).text() == "Risolto"
    assert page.overview_table.item(0, 1).text() == "Parziale"
    assert page.overview_table.item(1, 1).text() == "Errore"


def test_risk_report_renders_real_line_breaks(app):
    page = ResultsPage()
    page.show_result(_sample_result())
    text = page.risk_details.toPlainText()
    assert "\\n" not in text
    assert "Evidenze" in text


def test_failed_scan_shows_engine_error(app):
    page = ResultsPage()
    failed = ScanResult(
        scan_id="scan-2", domain="bad", status="failed", error="Il dominio inserito non è valido."
    )
    page.show_result(failed)
    assert page.status_badge.text() == "NON RIUSCITA"
    assert "non è valido" in page.domain_details.toPlainText()


def test_theme_can_be_switched_and_restored(app):
    apply_theme("light", app, persist=False)
    assert current() is LIGHT
    assert LIGHT.window in app.styleSheet()
    apply_theme("dark", app, persist=False)
    assert current() is DARK


class FakeHistoryDatabase:
    def __init__(self):
        self.details = {
            "scan_id": "scan-1",
            "domain": "example.com",
            "status": "completed",
            "started_at": "2026-12-02T08:00:00",
            "completed_at": "2026-12-02T08:00:30",
            "modules": [{"module_name": "domain_scanner", "success": True, "error": None}],
            "findings": [
                {
                    "finding_type": "subdomain",
                    "indicator": "api.example.com",
                    "level": "resolved",
                    "score": None,
                    "source": "crtsh",
                }
            ],
        }

    def get_scan_history(self):
        return [
            {
                "scan_id": "scan-1",
                "domain": "example.com",
                "status": "completed",
                "started_at": "2026-12-02T08:00:00",
                "modules_count": 1,
                "findings_count": 1,
            }
        ]

    def get_scan_details(self, scan_id):
        return self.details if scan_id == "scan-1" else None


def test_history_page_lists_scans_and_opens_details(app, monkeypatch):
    from gui import scan_details_dialog
    from gui.pages import HistoryPage

    opened = []
    monkeypatch.setattr(
        scan_details_dialog.ScanDetailsDialog, "exec", lambda dialog: opened.append(dialog)
    )
    page = HistoryPage(FakeHistoryDatabase())
    page.load_history()

    assert page.history_table.rowCount() == 1
    assert page.history_table.item(0, 2).text() == "Completata"
    page.view.search.setText("nessuna corrispondenza")
    assert page.history_table.isRowHidden(0)
    page.view.search.clear()

    page.show_scan_details(0)
    assert len(opened) == 1
    tree = opened[0].tree
    assert tree.topLevelItemCount() > 0


@pytest.mark.parametrize(
    ("url", "host", "confirmed", "title"),
    [
        ("", "", True, "Dati mancanti"),
        ("https://example.com", "example.com", False, "Autorizzazione richiesta"),
        ("http://example.com", "example.com", True, "URL non valido"),
        ("https://other.example.com", "example.com", True, "Host non corrispondente"),
    ],
)
def test_screenshot_capture_validates_authorisation(app, monkeypatch, url, host, confirmed, title):
    from gui.pages import ScreenshotsPage, screenshots_page

    warnings = []
    monkeypatch.setattr(
        screenshots_page.QMessageBox, "warning", lambda parent, t, text: warnings.append(t)
    )
    page = ScreenshotsPage()
    page.screenshot_url_input.setText(url)
    page.screenshot_authorised_host_input.setText(host)
    page.screenshot_authorisation_check.setChecked(confirmed)

    page.start_screenshot_capture()

    assert warnings == [title]
    assert not page.is_busy()


def test_schedules_page_prefills_domain_only_when_empty(app):
    from gui.pages import SchedulesPage

    page = SchedulesPage()
    page.prefill_domain("example.com")
    page.prefill_domain("other.com")
    assert page.schedule_domain_input.text() == "example.com"
    assert SchedulesPage._format_schedule_interval(10080) == "Ogni 7 g"
