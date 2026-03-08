"""Tests for progress bar utilities."""

from rich.progress import Progress

from my_python_template.utils.progress import create_progress, progress_context


class TestCreateProgress:
    def test_returns_progress_instance(self) -> None:
        progress = create_progress()
        assert isinstance(progress, Progress)

    def test_has_expected_columns(self) -> None:
        progress = create_progress()
        column_types = [type(col).__name__ for col in progress.columns]
        assert "SpinnerColumn" in column_types
        assert "BarColumn" in column_types
        assert "TextColumn" in column_types
        assert "TimeElapsedColumn" in column_types
        assert "TimeRemainingColumn" in column_types


class TestProgressContext:
    def test_yields_progress_and_task_id(self) -> None:
        with progress_context("test task", total=10) as (progress, task_id):
            assert isinstance(progress, Progress)
            assert task_id is not None

    def test_task_total_is_set(self) -> None:
        with progress_context("task", total=5) as (progress, task_id):
            task = progress.tasks[task_id]
            assert task.total == 5

    def test_description_contains_text(self) -> None:
        with progress_context("my description", total=1) as (progress, task_id):
            task = progress.tasks[task_id]
            assert "my description" in task.description

    def test_advance_works(self) -> None:
        with progress_context("advancing", total=3) as (progress, task_id):
            progress.advance(task_id)
            progress.advance(task_id)
            task = progress.tasks[task_id]
            assert task.completed == 2
