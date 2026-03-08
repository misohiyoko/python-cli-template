"""動作確認用エントリポイント."""

import asyncio

from my_python_template.utils.parallel import RetryConfig, WorkerBase, run_parallel


class DummyWorker(WorkerBase[int, str]):
    """動作確認用ダミーワーカー."""

    async def process(self, task: int) -> str:
        self.update_status(f"Processing #{task}")
        await asyncio.sleep(0.1)
        return f"result_{task}"


async def main() -> None:
    workers = [DummyWorker() for _ in range(4)]
    tasks = list(range(20))
    results = await run_parallel(workers, tasks, overall_description="Test run")
    print(f"完了: {sum(r.success for r in results)}/{len(results)}")


if __name__ == "__main__":
    asyncio.run(main())
