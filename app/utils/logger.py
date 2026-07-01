from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

SECRET_HINTS = ("secret", "token", "api_key", "authorization", "client_secret")


class SecretRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        lowered = message.lower()
        if any(hint in lowered for hint in SECRET_HINTS):
            record.msg = "[redacted sensitive log message]"
            record.args = ()
        return True


def setup_logger(log_dir: Path, level: str = "INFO") -> logging.Logger:
    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("linkedin_ctv_agent")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s - %(message)s")
    redactor = SecretRedactionFilter()

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(redactor)

    file_handler = RotatingFileHandler(
        log_dir / "agent.log",
        maxBytes=1_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(redactor)

    logger.addHandler(console)
    logger.addHandler(file_handler)
    return logger
