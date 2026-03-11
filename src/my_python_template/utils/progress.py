"""共通プログレスバーユーティリティ."""

import sys
from collections.abc import Generator
from contextlib import contextmanager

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


def _make_console() -> Console:
    """Create a Console with UTF-8 encoding on Windows if needed."""
    if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
        try:
            if sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    return Console(legacy_windows=False)


def create_progress() -> Progress:
    """標準的なプログレスバーを作成する.

    Returns:
        設定済みのProgressインスタンス

    """
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        TimeRemainingColumn(),
        console=_make_console(),
    )


@contextmanager
def progress_context(description: str, total: int) -> Generator[tuple[Progress, TaskID], None, None]:
    """プログレスバーのコンテキストマネージャー.

    Args:
        description: タスクの説明
        total: 総タスク数

    Yields:
        Progress インスタンスと TaskID のタプル

    """
    with create_progress() as progress:
        task_id = progress.add_task(f"[cyan]{description}", total=total)
        yield progress, task_id
