"""Tests for parallel processing utilities."""

import asyncio
from typing import Any

import pytest

from my_python_template.utils.parallel import (
    ParallelProcessor,
    RetryConfig,
    TaskResult,
    WorkerBase,
    run_parallel,
)


class EchoWorker(WorkerBase[int, str]):
    """Worker that echoes input as string."""

    async def process(self, task: int) -> str:
        return f"result_{task}"


class FailingWorker(WorkerBase[int, str]):
    """Worker that always raises."""

    async def process(self, task: int) -> str:
        raise ValueError(f"failed on {task}")


class CountingWorker(WorkerBase[int, str]):
    """Worker that counts attempts."""

    def __init__(self) -> None:
        super().__init__()
        self.attempts: list[int] = []

    async def process(self, task: int) -> str:
        self.attempts.append(task)
        if len(self.attempts) < 3:
            raise RuntimeError("not yet")
        return "ok"


class SlowWorker(WorkerBase[int, str]):
    async def process(self, task: int) -> str:
        await asyncio.sleep(0.01)
        return f"slow_{task}"


class TestRetryConfig:
    def test_defaults(self) -> None:
        config = RetryConfig()
        assert config.max_attempts == 3
        assert config.wait_strategy == "fixed"
        assert config.wait_seconds == 1.0

    def test_custom_values(self) -> None:
        config = RetryConfig(max_attempts=5, wait_strategy="exponential", wait_max=30.0)
        assert config.max_attempts == 5
        assert config.wait_strategy == "exponential"
        assert config.wait_max == 30.0


class TestTaskResult:
    def test_success_when_no_error(self) -> None:
        result: TaskResult[int, str] = TaskResult(
            task=1, result="ok", error=None, worker_index=0, attempts=1
        )
        assert result.success is True

    def test_failure_when_error(self) -> None:
        result: TaskResult[int, str] = TaskResult(
            task=1, result=None, error=ValueError("oops"), worker_index=0, attempts=1
        )
        assert result.success is False


class TestWorkerBase:
    def test_update_status_without_callback(self) -> None:
        worker = EchoWorker()
        # Should not raise
        worker.update_status("some status")

    def test_update_status_calls_callback(self) -> None:
        worker = EchoWorker()
        received: list[str] = []
        worker._set_progress_callback(received.append)
        worker.update_status("hello")
        assert received == ["hello"]

    def test_process_is_abstract(self) -> None:
        with pytest.raises(TypeError):
            WorkerBase()  # type: ignore[abstract]


class TestParallelProcessor:
    def test_basic_processing(self) -> None:
        workers = [EchoWorker() for _ in range(2)]
        tasks = list(range(5))
        results = asyncio.run(ParallelProcessor(workers).run(tasks))
        assert len(results) == 5
        assert all(r.success for r in results)

    def test_preserves_order(self) -> None:
        workers = [EchoWorker() for _ in range(2)]
        tasks = list(range(10))
        results = asyncio.run(ParallelProcessor(workers).run(tasks))
        for i, r in enumerate(results):
            assert r.result == f"result_{i}"

    def test_failing_worker_records_error(self) -> None:
        workers = [FailingWorker()]
        results = asyncio.run(
            ParallelProcessor(workers, RetryConfig(max_attempts=1)).run([1, 2, 3])
        )
        assert all(not r.success for r in results)
        assert all(r.error is not None for r in results)

    def test_empty_tasks(self) -> None:
        workers = [EchoWorker()]
        results = asyncio.run(ParallelProcessor(workers).run([]))
        assert results == []

    def test_more_workers_than_tasks(self) -> None:
        workers = [EchoWorker() for _ in range(5)]
        results = asyncio.run(ParallelProcessor(workers).run([1, 2]))
        assert len(results) == 2

    def test_retry_config_applied(self) -> None:
        config = RetryConfig(max_attempts=1, wait_seconds=0)
        workers = [FailingWorker()]
        results = asyncio.run(ParallelProcessor(workers, config).run([42]))
        assert results[0].attempts == 1
        assert not results[0].success

    def test_slow_workers(self) -> None:
        workers = [SlowWorker() for _ in range(3)]
        tasks = list(range(9))
        results = asyncio.run(ParallelProcessor(workers).run(tasks))
        assert len(results) == 9
        assert all(r.success for r in results)


class TestRunParallel:
    def test_basic(self) -> None:
        workers = [EchoWorker() for _ in range(2)]
        results = asyncio.run(run_parallel(workers, range(5)))
        assert len(results) == 5
        assert all(r.success for r in results)

    def test_with_retry_config(self) -> None:
        workers = [FailingWorker()]
        config = RetryConfig(max_attempts=2, wait_seconds=0)
        results = asyncio.run(run_parallel(workers, [1], retry_config=config))
        assert not results[0].success

    def test_with_description(self) -> None:
        workers = [EchoWorker()]
        results = asyncio.run(run_parallel(workers, [1], overall_description="Custom desc"))
        assert results[0].success
