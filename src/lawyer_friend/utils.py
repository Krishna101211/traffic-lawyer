import logging
import re
import time
import hashlib
from typing import Optional, Tuple
from .config import config


class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        import json

        return json.dumps(log_entry)


def setup_logging(name: str = "lawyer_friend") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
        logger.setLevel(getattr(logging, config.log_level, logging.INFO))
    return logger


logger = setup_logging()


def validate_input(text: str) -> Tuple[bool, Optional[str]]:
    if not text or not text.strip():
        return False, "Empty input"

    if len(text) > config.security.max_input_length:
        return (
            False,
            f"Input too long (max {config.security.max_input_length} characters)",
        )

    text_lower = text.lower()
    for pattern in config.security.blocked_patterns:
        if pattern in text_lower:
            logger.warning("Blocked pattern detected", extra={"pattern": pattern})
            return False, "Input contains disallowed content"

    return True, None


def sanitize_input(text: str) -> str:
    sanitized = text.strip()
    sanitized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", sanitized)
    sanitized = re.sub(r"\s+", " ", sanitized)
    return sanitized


def extract_retry_delay(error: Exception) -> float:
    msg = str(error)
    match = re.search(r"retry after ([\d.]+)", msg, re.IGNORECASE)
    if match:
        return float(match.group(1))
    match = re.search(r"retry in ([\d.]+)s", msg, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return 5.0


def is_quota_exhausted(error: Exception) -> bool:
    msg = str(error)
    return "429" in msg or "RATE_LIMIT" in msg or "quota" in msg.lower()


def generate_cache_key(text: str) -> str:
    normalized = text.lower().strip()
    return hashlib.sha256(normalized.encode()).hexdigest()[:16]


class Timer:
    def __init__(self, name: str = ""):
        self.name = name
        self.start_time = 0.0
        self.elapsed = 0.0

    def __enter__(self):
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed = time.perf_counter() - self.start_time
        logger.debug(
            f"Timer: {self.name}",
            extra={
                "timer_name": self.name,
                "elapsed_ms": round(self.elapsed * 1000, 2),
            },
        )
