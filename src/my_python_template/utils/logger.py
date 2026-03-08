"""Logging utilities with Rich and JSON formatter support."""

import logging
from pathlib import Path

from pythonjsonlogger.json import JsonFormatter
from rich.logging import RichHandler

FORMATTER = "%(asctime)s | %(levelname)s | %(name)s | %(module)s:%(lineno)d | %(message)s"


class NoNewlineFormatter(logging.Formatter):
    """Custom formatter that removes newlines from log messages."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record and remove newlines.

        Args:
            record: Log record to format

        Returns:
            Formatted log message without newlines

        """
        original_msg = record.msg
        original_args = record.args

        # Clean message
        clean_message = record.getMessage().replace("\n", " ").replace("\r", " ")

        record.msg = clean_message
        record.args = ()

        try:
            result = super().format(record)
        finally:
            record.msg = original_msg
            record.args = original_args

        return result


def setup_logger(
    log_file: Path,
    file_level: int = logging.INFO,
    stream_level: int = logging.DEBUG,
    no_console: bool = False,
    project_name: str = "app",
) -> logging.Logger:
    """Create and configure logger with file handler only (no console output).

    Args:
        log_file: Path to log file
        file_level: Log level for file output
        stream_level: Log level for stream output
        no_console: Disable console output if True
        project_name: Logger name (used as root logger name)

    Returns:
        Configured logger instance

    """
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(project_name)
    logger.setLevel(file_level)

    # Remove existing handlers to avoid duplicate logs
    if logger.hasHandlers():
        logger.handlers.clear()

    formatter = NoNewlineFormatter(FORMATTER)

    # File handler
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(JsonFormatter(fmt=FORMATTER, json_ensure_ascii=False))
    logger.addHandler(file_handler)
    if no_console:
        return logger
    # Stream handler
    stream_handler = RichHandler(rich_tracebacks=True, show_time=False, show_path=False, enable_link_path=True)
    stream_handler.setFormatter(formatter)
    stream_handler.setLevel(stream_level)
    logger.addHandler(stream_handler)

    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Get logger instance for a module.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Logger instance

    """
    return logging.getLogger(name or __name__)
