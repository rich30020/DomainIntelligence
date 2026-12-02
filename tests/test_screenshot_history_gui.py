"""Tests: Screenshot history table on the screenshot page."""

from gui.main_window import MainWindow


def test_screenshot_tab_is_available():
    window = MainWindow()
    try:
        assert window.results_page.results_tabs.count() > 0
        assert window.screenshots_page.screenshot_history_table.columnCount() == 7
        assert hasattr(window.screenshots_page, "open_screenshot_history_record")
    finally:
        window.close()
