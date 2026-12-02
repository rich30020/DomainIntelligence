"""Tests for the application logging setup."""

import logging
import sys

import pytest

import app_logging


@pytest.fixture
def clean_root_logger(monkeypatch):
    root = logging.getLogger()
    before = list(root.handlers)
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)
    yield root
    for handler in root.handlers[:]:
        if handler not in before:
            root.removeHandler(handler)
            handler.close()


def test_configure_logging_writes_to_the_log_file_once(tmp_path, clean_root_logger):
    path = app_logging.configure_logging(log_dir=tmp_path)
    app_logging.configure_logging(log_dir=tmp_path)

    logging.getLogger("tests").warning("hello from the test")
    for handler in clean_root_logger.handlers:
        handler.flush()

    assert path == tmp_path / app_logging.LOG_FILE_NAME
    assert path.read_text(encoding="utf-8").count("hello from the test") == 1


def test_uncaught_exceptions_are_logged(tmp_path, clean_root_logger, monkeypatch):
    path = app_logging.configure_logging(log_dir=tmp_path)
    monkeypatch.setattr(sys, "__excepthook__", lambda *args: None)

    try:
        raise RuntimeError("crash for the log")
    except RuntimeError:
        sys.excepthook(*sys.exc_info())
    for handler in clean_root_logger.handlers:
        handler.flush()

    content = path.read_text(encoding="utf-8")
    assert "Uncaught exception" in content
    assert "crash for the log" in content
