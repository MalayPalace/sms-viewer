"""
Logging setup for SMS Viewer.

Logs are written to a ``logs`` directory next to the SQLite database (by default
``~/.sms-viewer/logs/``). The file rolls over at ``LOG_MAX_BYTES`` and keeps
``LOG_BACKUP_COUNT`` old files. Message bodies, phone numbers and search text
are never logged.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR_NAME = "logs"
LOG_FILE_NAME = "sms-viewer.log"
LOG_MAX_BYTES = 5 * 1024 * 1024
LOG_BACKUP_COUNT = 7
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"

# Loggers that receive the file handler. ``sms_viewer.*`` covers the app's
# modules; ``flask.app`` carries Flask's unhandled-exception logs.
_LOGGER_NAMES = ("sms_viewer", "flask.app")
_HANDLER_MARK = "_sms_viewer_file_handler"

_logger = logging.getLogger(__name__)


def get_log_path(db_path: Path) -> Path:
    """Return the log file path for a database located at *db_path*."""
    return Path(db_path).parent / LOG_DIR_NAME / LOG_FILE_NAME


def setup_logging(db_path: Path, level: int = logging.INFO) -> Path | None:
    """Attach a rotating file handler for the app's loggers.

    Safe to call more than once (for example when several apps are created in
    tests): any handler installed by a previous call is replaced.

    Returns the log file path, or ``None`` if the file could not be opened.
    """
    log_path = get_log_path(db_path)

    for name in _LOGGER_NAMES:
        logger = logging.getLogger(name)
        logger.setLevel(level)
        for handler in list(logger.handlers):
            if getattr(handler, _HANDLER_MARK, False):
                logger.removeHandler(handler)
                handler.close()

    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            log_path,
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
    except OSError as err:
        _logger.error("Could not open log file %s: %s", log_path, err)
        return None

    setattr(handler, _HANDLER_MARK, True)
    handler.setLevel(level)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    for name in _LOGGER_NAMES:
        logging.getLogger(name).addHandler(handler)

    _logger.info("Logging to %s (level=%s)", log_path, logging.getLevelName(level))
    return log_path
