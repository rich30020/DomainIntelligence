"""Tests: Screenshot page availability in the main window."""

from PySide6.QtWidgets import QApplication

from gui.main_window import MainWindow


def test_screenshot_tab_is_available():
    _app = QApplication.instance() or QApplication([])  # keep a live QApplication
    window = MainWindow()
    assert "screenshots" in window.sidebar.page_keys()
    window.navigate("screenshots")
    assert window.stack.currentWidget() is window.screenshots_page
    assert window.screenshots_page.capture_screenshot_button.isEnabled()
    window.close()
