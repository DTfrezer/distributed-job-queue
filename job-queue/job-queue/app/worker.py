import logging
import os
import socket
import threading
import time

from . import queue
from .db import Job, SessionLocal, init_db
from .handlers import HANDLERS

log = logging.getLogger("worker")


def _keep_alive(job: Job, done: threading.Event) -> None:
    while not done.wait(queue.LEASE_SECONDS / 3):
        try:
            with SessionLocal() as db:
                if not queue.heartbeat(db, job):
                    return
        except Exception:
            log.exception("Heartbeat failed for job %s", job.id)


def run_once(worker_id: str) -> bool:
    """Process one job. Returns False if the queue had nothing ready."""
    with SessionLocal() as db:
        job = queue.claim(db, worker_id)
        if job is None:
            return False
        done = threading.Event()
        threading.Thread(target=_keep_alive, args=(job, done), daemon=True).start()
        try:
            result = HANDLERS[job.type](job.payload)
        except Exception as exc:
            log.warning("Job %s failed: %s", job.id, exc)
            queue.fail(db, job, f"{type(exc).__name__}: {exc}")
        else:
            queue.complete(db, job, result)
            log.info("Job %s succeeded", job.id)
        finally:
            done.set()
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    init_db()
    worker_id = f"{socket.gethostname()}-{os.getpid()}"
    log.info("Worker %s started", worker_id)
    while True:
        if not run_once(worker_id):
            time.sleep(1)


if __name__ == "__main__":
    main()
