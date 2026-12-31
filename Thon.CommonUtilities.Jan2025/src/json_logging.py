import json
import logging
from pathlib import Path
from types import TracebackType
from typing import Any

from number_and_time_formatting import get_current_utc_iso8601_timestamp


class JsonFileHandler(logging.FileHandler):
    """
    Custom logging handler that writes each log record as a flat JSON object.
    Thread-safe: uses a persistent lock for all writes.
    """

    def __init__(self, filename: str, mode: str = "a", encoding: str | None = None, delay: bool = False) -> None:
        super().__init__(filename, mode=mode, encoding=encoding, delay=delay)
        import threading

        self._stream_lock = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        log_entry: dict[str, Any] = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "name": record.name,  # Changed from 'logger' to 'name'
            "message": record.getMessage(),
        }
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        # Add extra fields (flat only)
        for key, value in record.__dict__.items():
            if key not in log_entry and key not in (
                "msg",
                "args",
                "exc_info",
                "exc_text",
                "levelno",
                "pathname",
                "filename",
                "module",
                "funcName",
                "lineno",
                "created",
                "msecs",
                "relativeCreated",
                "thread",
                "threadName",
                "processName",
                "process",
                "logger",  # Exclude 'logger'
            ):
                if not isinstance(value, dict | list):
                    log_entry[key] = value
                else:
                    log_entry[key] = str(value)
        with self._stream_lock:
            if self.stream is None:
                self.stream = self._open()
            self.stream.write(json.dumps(log_entry) + "\n")
            self.flush()

    def formatTime(self, record: logging.LogRecord) -> str:  # noqa: N802 (overrides logging.Formatter)
        iso_utc_timestamp = get_current_utc_iso8601_timestamp()
        return iso_utc_timestamp

    def formatException(  # noqa: N802 (overrides logging.Formatter)
        self, exc_info: tuple[type[BaseException] | None, BaseException | None, TracebackType | None]
    ) -> str:
        import traceback

        return "".join(traceback.format_exception(*exc_info))


def setup_json_logging(log_directory: str) -> None:
    """
    Set up JSON logging to two files in the specified directory:
    - info.log.json for INFO level logs
    - events.log.json for all other levels
    At the beginning of each run, clear the log files if they exist.
    """
    log_dirpath = Path(log_directory)
    log_dirpath.mkdir(parents=True, exist_ok=True)
    info_log_path = log_dirpath / "info.log.json"
    events_log_path = log_dirpath / "events.log.json"

    # Clear the log files if they exist
    for log_path in (info_log_path, events_log_path):
        if log_path.exists():
            with log_path.open("w", encoding="utf-8"):
                pass  # Truncate the file

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers = []

    class InfoOnlyFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            return record.levelno == logging.INFO

    class NotInfoFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            return record.levelno != logging.INFO

    info_handler = JsonFileHandler(str(info_log_path), mode="a", encoding="utf-8")
    info_handler.setLevel(logging.INFO)
    info_handler.addFilter(InfoOnlyFilter())

    events_handler = JsonFileHandler(str(events_log_path), mode="a", encoding="utf-8")
    events_handler.setLevel(logging.DEBUG)
    events_handler.addFilter(NotInfoFilter())

    root_logger.addHandler(info_handler)
    root_logger.addHandler(events_handler)


def log_event(
    logger: logging.Logger,
    *,
    message: str,
    level: int,
    exception: Exception | None = None,
    extra_fields: dict[str, Any] | None = None,
) -> None:
    """
    Log an event with required keyword-only message and level (must be a Python logging constant), plus optional exception and extra fields.
    Ensures stack traces are included in the JSON log output for exceptions.

    Parameters:
        logger (logging.Logger): The logger instance.
        message (str): The log message. (Required keyword)
        level (int): Logging level, must be one of logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL.
        exception (Exception, optional): Exception to log (if any).
        extra_fields (dict, optional): Additional flat key-value pairs to include in the log.

    Usage:
        log_event(logger, message="Debug message", level=logging.DEBUG)
        log_event(logger, message="Info message", level=logging.INFO)
        log_event(logger, message="Warning message", level=logging.WARNING)
        log_event(logger, message="Error message", level=logging.ERROR)
        log_event(logger, message="Critical message", level=logging.CRITICAL)
    """
    allowed_levels = {logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.CRITICAL}
    if level not in allowed_levels:
        raise ValueError(f"Invalid log level: {level}. Allowed levels: {allowed_levels}")

    # Work on a copy so the caller's dict is not modified.
    extra_fields = dict(extra_fields) if extra_fields else {}
    for key, value in list(extra_fields.items()):
        if isinstance(value, dict | list):
            extra_fields[key] = str(value)
    if exception is not None:
        # Pass exc_info=True to ensure stack trace is included
        logger.log(level, message, exc_info=True, extra=extra_fields)
    else:
        logger.log(level, message, extra=extra_fields)
