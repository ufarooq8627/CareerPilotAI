import json
import logging
from datetime import datetime, timezone
from typing import Any


APPLICATION_LOGGER_NAME = "careerpilot"
_STANDARD_LOG_RECORD_FIELDS = frozenset(logging.makeLogRecord({}).__dict__)


class JsonFormatter(logging.Formatter):
    """Render application logs as single-line JSON records."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        for field_name, value in record.__dict__.items():
            if field_name not in _STANDARD_LOG_RECORD_FIELDS and not field_name.startswith("_"):
                payload[field_name] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, default=str)


def configure_logging() -> None:
    """Configure the application logger once without changing global logging."""
    application_logger = logging.getLogger(APPLICATION_LOGGER_NAME)
    if application_logger.handlers:
        return

    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    application_logger.addHandler(handler)
    application_logger.setLevel(logging.INFO)
    application_logger.propagate = False


def get_logger(name: str) -> logging.Logger:
    """Return a configured structured logger in the CareerPilot namespace."""
    configure_logging()
    return logging.getLogger(f"{APPLICATION_LOGGER_NAME}.{name}")
