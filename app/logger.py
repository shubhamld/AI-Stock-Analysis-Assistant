import json
import logging
import os
from logging.handlers import RotatingFileHandler


class JSONFormatter(logging.Formatter):
    _STANDARD_ATTRS = {
        "args", "asctime", "created", "exc_info", "exc_text", "filename",
        "funcName", "levelname", "levelno", "lineno", "module",
        "msecs", "message", "msg", "name", "pathname", "process",
        "processName", "relativeCreated", "stack_info", "thread", "threadName",
        "taskName",
    }

    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
        }
        for key, value in record.__dict__.items():
            if key not in self._STANDARD_ATTRS:
                log_entry[key] = value
        return json.dumps(log_entry)


def _build_logger(name: str) -> logging.Logger:
    from app.config import settings

    _logger = logging.getLogger(name)
    if not _logger.handlers:
        log_dir = os.path.dirname(os.path.abspath(__file__))
        log_path = os.path.join(log_dir, "..", "backend_debug.log")
        handler = RotatingFileHandler(
            os.path.normpath(log_path),
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
        )
        handler.setFormatter(JSONFormatter())
        _logger.addHandler(handler)
        _logger.setLevel(logging.DEBUG if settings.debug else logging.INFO)
    return _logger


logger = _build_logger("stock_assistant")
