"""Automated tests for test screenshot gui.

These tests protect expected behavior and help detect regressions in the
Domain Intelligence implementation.
"""

from PySide6.QtWidgets import QApplication

from gui.main_window import MainWindow


def test_screenshot_tab_is_available():
    """Verify expected behavior for screenshot tab is available.
    Arrange the inputs, execute the operation, and assert its observable result.
    """
    _app = QApplication.instance() or QApplication([])  # keep a live QApplication
    window = MainWindow()
    assert "screenshots" in window.sidebar.page_keys()
    window.navigate("screenshots")
    assert window.stack.currentWidget() is window.screenshots_page
    assert window.screenshots_page.capture_screenshot_button.isEnabled()
    window.close()
