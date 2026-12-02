"""Application-wide logging: a rotating file in the user data folder plus the console."""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType

from app_paths import get_writable_dir

LOG_FILE_NAME = "domain_intelligence.log"
_FORMAT = "%(asctime)s %(levelname)-8s %(name)s: %(message)s"
_MARKER = "_domain_intelligence_handler"

logger = logging.getLogger(__name__)


def configure_logging(level: int = logging.INFO, log_dir: Path | None = None) -> Path:
    """Install the file and console handlers once and return the log file path.

    The file rotates at 1 MB and keeps five backups, so diagnostics are
    available after a problem without growing without bound.
    """
    directory = Path(log_dir) if log_dir is not None else get_writable_dir("logs")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / LOG_FILE_NAME

    root = logging.getLogger()
    root.setLevel(level)
    if not any(getattr(handler, _MARKER, False) for handler in root.handlers):
        formatter = logging.Formatter(_FORMAT)
        file_handler = RotatingFileHandler(
            path, maxBytes=1_000_000, backupCount=5, encoding="utf-8"
        )
        console_handler = logging.StreamHandler()
        for handler in (file_handler, console_handler):
            handler.setFormatter(formatter)
            setattr(handler, _MARKER, True)
            root.addHandler(handler)

    # HTTP client libraries log every request at INFO level.
    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    sys.excepthook = _log_uncaught_exception
    return path


def _log_uncaught_exception(
    exc_type: type[BaseException],
    exc_value: BaseException,
    traceback: TracebackType | None,
) -> None:
    """Record crashes (including exceptions raised in Qt slots) before the default hook."""
    if not issubclass(exc_type, KeyboardInterrupt):
        logger.critical("Uncaught exception", exc_info=(exc_type, exc_value, traceback))
    sys.__excepthook__(exc_type, exc_value, traceback)
