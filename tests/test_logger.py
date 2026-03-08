"""Tests for logger utilities."""

import logging
from pathlib import Path

import pytest

from my_python_template.utils.logger import NoNewlineFormatter, get_logger, setup_logger


class TestNoNewlineFormatter:
    def test_removes_newlines(self) -> None:
        formatter = NoNewlineFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="line1\nline2\rline3",
            args=(),
            exc_info=None,
        )
        result = formatter.format(record)
        assert "\n" not in result
        assert "\r" not in result
        assert "line1 line2 line3" in result

    def test_preserves_original_record(self) -> None:
        formatter = NoNewlineFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="hello\nworld",
            args=(),
            exc_info=None,
        )
        original_msg = record.msg
        formatter.format(record)
        assert record.msg == original_msg

    def test_plain_message_unchanged(self) -> None:
        formatter = NoNewlineFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="",
            lineno=0,
            msg="simple message",
            args=(),
            exc_info=None,
        )
        result = formatter.format(record)
        assert "simple message" in result


class TestSetupLogger:
    def test_creates_log_file(self, tmp_path: Path) -> None:
        log_file = tmp_path / "test.log"
        logger = setup_logger(log_file, project_name="test_create")
        logger.info("test message")
        # flush handlers
        for handler in logger.handlers:
            handler.flush()
        assert log_file.exists()

    def test_creates_parent_dirs(self, tmp_path: Path) -> None:
        log_file = tmp_path / "subdir" / "nested" / "test.log"
        setup_logger(log_file, project_name="test_dirs")
        assert log_file.parent.exists()

    def test_no_console_mode(self, tmp_path: Path) -> None:
        log_file = tmp_path / "test.log"
        logger = setup_logger(log_file, no_console=True, project_name="test_no_console")
        # Only file handler, no stream handler
        assert len(logger.handlers) == 1
        assert isinstance(logger.handlers[0], logging.FileHandler)

    def test_with_console_has_two_handlers(self, tmp_path: Path) -> None:
        log_file = tmp_path / "test.log"
        logger = setup_logger(log_file, no_console=False, project_name="test_with_console")
        assert len(logger.handlers) == 2

    def test_no_duplicate_handlers_on_repeated_call(self, tmp_path: Path) -> None:
        log_file = tmp_path / "test.log"
        setup_logger(log_file, project_name="test_dedup")
        setup_logger(log_file, project_name="test_dedup")
        logger = logging.getLogger("test_dedup")
        assert len(logger.handlers) == 2  # file + stream, not 4

    def test_log_file_has_json_content(self, tmp_path: Path) -> None:
        log_file = tmp_path / "test.log"
        logger = setup_logger(log_file, no_console=True, project_name="test_json")
        logger.info("json test")
        for handler in logger.handlers:
            handler.flush()
        content = log_file.read_text(encoding="utf-8")
        assert "json test" in content
        assert "{" in content  # JSON format


class TestGetLogger:
    def test_returns_logger(self) -> None:
        logger = get_logger("test_module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module"

    def test_default_name(self) -> None:
        logger = get_logger()
        assert isinstance(logger, logging.Logger)

    def test_same_name_returns_same_instance(self) -> None:
        logger1 = get_logger("same_name")
        logger2 = get_logger("same_name")
        assert logger1 is logger2
