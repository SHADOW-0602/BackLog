"""Standalone job worker.

Run with:  python -m app.worker.runner

The same processing logic is available over HTTP via
`POST /api/v1/jobs/process`, so this process is optional — it simply keeps the
queue drained on its own schedule.
"""

import asyncio
import signal

from app.core.config import settings
from app.core.database import init_db_pool, close_db_pool
from app.core.logging import setup_logging, get_logger
from app.worker.processor import run_pending_jobs

setup_logging()
logger = get_logger(__name__)


class JobWorker:
    def __init__(self):
        self.running = False
        self.poll_interval = settings.worker_poll_interval

    async def start(self):
        await init_db_pool()
        self.running = True
        logger.info("Worker started")

        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, self._shutdown)

        while self.running:
            try:
                handled = await run_pending_jobs(limit=5)
                if handled:
                    logger.info(f"Drained {handled} job(s)")
            except Exception as e:
                logger.error(f"Worker error: {e}", exc_info=True)
            await asyncio.sleep(self.poll_interval)

        await close_db_pool()
        logger.info("Worker stopped")

    def _shutdown(self):
        logger.info("Shutdown signal received")
        self.running = False


async def main():
    await JobWorker().start()


if __name__ == "__main__":
    asyncio.run(main())