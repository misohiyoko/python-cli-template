"""固定数ワーカーへタスクキューから振り分ける汎用並列処理モジュール."""

from __future__ import annotations

import asyncio
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential, wait_fixed

TaskT = TypeVar("TaskT")
ResultT = TypeVar("ResultT")


def _make_console() -> Console:
    """Create a Console with UTF-8 encoding on Windows if needed."""
    if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
        try:
            if sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # ty:ignore[call-non-callable]
        except Exception:  # noqa: BLE001
            pass
    return Console(legacy_windows=False)


class WorkerBase(ABC, Generic[TaskT, ResultT]):
    """並列処理ワーカーの基底クラス。

    サブクラスは process() を実装し、処理中に update_status() を
    呼び出すことで個別プログレスバーの説明を更新できる。
    """

    def __init__(self) -> None:
        self._progress_callback: Callable[[str], None] | None = None

    def _set_progress_callback(self, cb: Callable[[str], None]) -> None:
        self._progress_callback = cb

    def update_status(self, description: str) -> None:
        """処理中の状態を個別バーに反映する (process 内から呼ぶ)."""
        if self._progress_callback is not None:
            self._progress_callback(description)

    @abstractmethod
    async def process(self, task: TaskT) -> ResultT:
        """タスクを処理して結果を返す."""
        ...


@dataclass
class RetryConfig:
    """リトライ設定."""

    max_attempts: int = 3
    wait_strategy: Literal["fixed", "exponential"] = "fixed"
    wait_seconds: float = 1.0
    wait_multiplier: float = 1.0
    wait_max: float = 10.0


@dataclass
class TaskResult(Generic[TaskT, ResultT]):
    """タスク実行結果."""

    task: TaskT
    result: ResultT | None
    error: BaseException | None
    worker_index: int
    attempts: int

    @property
    def success(self) -> bool:
        """成功したかどうか."""
        return self.error is None


class ParallelProcessor(Generic[TaskT, ResultT]):
    """固定数ワーカーでタスクキューを並列処理するクラス."""

    def __init__(
        self,
        workers: list[WorkerBase[TaskT, ResultT]],
        retry_config: RetryConfig | None = None,
    ) -> None:
        self._workers = workers
        self._retry_config = retry_config or RetryConfig(max_attempts=1)

    async def run(
        self,
        tasks: Iterable[TaskT],
        overall_description: str = "Processing",
    ) -> list[TaskResult[TaskT, ResultT]]:
        """タスク一覧を並列処理して結果を入力順で返す."""
        task_list = list(tasks)
        n_tasks = len(task_list)
        n_workers = len(self._workers)

        results: list[TaskResult[TaskT, ResultT] | None] = [None] * n_tasks

        queue: asyncio.Queue[tuple[int, TaskT]] = asyncio.Queue()
        for idx, task in enumerate(task_list):
            await queue.put((idx, task))

        progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=_make_console(),
        )

        with progress:
            overall_task = progress.add_task(f"[cyan]{overall_description}", total=n_tasks)
            worker_tasks: list[TaskID] = [
                progress.add_task(f"[green]Worker {i}: 待機中", total=None) for i in range(n_workers)
            ]

            async def _worker_loop(worker_index: int) -> None:
                worker = self._workers[worker_index]
                worker_task_id = worker_tasks[worker_index]

                def _update_status(description: str) -> None:
                    progress.update(worker_task_id, description=f"[green]Worker {worker_index}: {description}")

                worker._set_progress_callback(_update_status)

                while True:
                    try:
                        task_index, task = queue.get_nowait()
                    except asyncio.QueueEmpty:
                        break

                    progress.update(
                        worker_task_id,
                        description=f"[green]Worker {worker_index}: 処理中 (task #{task_index})",
                    )

                    task_result = await _process_with_retry(
                        worker=worker,
                        task=task,
                        retry_config=self._retry_config,
                        worker_index=worker_index,
                    )
                    results[task_index] = task_result
                    progress.advance(overall_task)
                    queue.task_done()

                progress.update(worker_task_id, description=f"[green]Worker {worker_index}: 完了")

            await asyncio.gather(*[_worker_loop(i) for i in range(n_workers)])

        return [r for r in results if r is not None]


async def _process_with_retry(
    worker: WorkerBase[TaskT, ResultT],
    task: TaskT,
    retry_config: RetryConfig,
    worker_index: int,
) -> TaskResult[TaskT, ResultT]:
    """リトライ付きでタスクを処理する."""
    if retry_config.wait_strategy == "exponential":
        wait = wait_exponential(
            multiplier=retry_config.wait_multiplier,
            max=retry_config.wait_max,
        )
    else:
        wait = wait_fixed(retry_config.wait_seconds)

    result: ResultT | None = None
    attempts = 0

    try:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(retry_config.max_attempts),
            wait=wait,
            reraise=False,
        ):
            with attempt:
                attempts += 1
                result = await worker.process(task)
        return TaskResult(
            task=task,
            result=result,
            error=None,
            worker_index=worker_index,
            attempts=attempts,
        )
    except Exception as exc:  # noqa: BLE001
        return TaskResult(
            task=task,
            result=None,
            error=exc,
            worker_index=worker_index,
            attempts=attempts,
        )


async def run_parallel(
    workers: list[WorkerBase[TaskT, ResultT]],
    tasks: Iterable[TaskT],
    retry_config: RetryConfig | None = None,
    overall_description: str = "Processing",
) -> list[TaskResult[TaskT, ResultT]]:
    """ParallelProcessor の薄いラッパー。

    Args:
        workers: ワーカーのリスト
        tasks: 処理するタスクのイテラブル
        retry_config: リトライ設定 (None の場合はリトライなし)
        overall_description: 全体プログレスバーの説明

    Returns:
        入力順序を保持した TaskResult のリスト

    """
    return await ParallelProcessor(workers, retry_config).run(tasks, overall_description)
