import json
import logging
import sys

from pathlib import Path
from datetime import datetime, timezone
from contextvars import ContextVar

from app.config.settings import settings


BASE_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)

handler = logging.FileHandler(LOG_DIR / "app.log")

logger = logging.getLogger("sistemabanco")
logger.addHandler(handler)

# identifica request_id atual
request_id_var = ContextVar("request_id", default=None)


class JsonFormatter(logging.Formatter):

    def format(self, record):

        log_data = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get()
        }

        allowed_fields = [
            "user_id",
            "transaction_type",
            "method",
            "path",
            "status_code",
            "duration_ms",
            "event"
        ]

        for field in allowed_fields:
            value = getattr(record, field, None)

            if value is not None:
                log_data[field] = value

        if record.exc_info:
            log_data["exception"] = self.formatException(
                record.exc_info
            )

        return json.dumps(log_data, ensure_ascii=False)


def setup_logging():

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    logging.basicConfig(
        level=settings.LOG_LEVEL,
        handlers=[handler],
        force=True
    )