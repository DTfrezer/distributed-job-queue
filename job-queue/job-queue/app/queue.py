"""Core queue logic: claim, complete, fail, heartbeat."""
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .db import Job, utcnow

LEASE_SECONDS = 30


def recover_expired(db: Session) -> None:
    """Return jobs from crashed workers to the queue, or mark them dead."""
    expired = (Job.status == "running", Job.locked_until < utcnow())
    db.execute(update(Job).where(*expired, Job.attempts >= Job.max_attempts)
               .values(status="dead", error="Worker lease expired"))
    db.execute(update(Job).where(*expired).values(status="queued", locked_by=None))
    db.commit()


def claim(db: Session, worker_id: str) -> Job | None:
    recover_expired(db)
    query = (select(Job)
             .where(Job.status == "queued", Job.run_at <= utcnow())
             .order_by(Job.priority.desc(), Job.id)
             .limit(1)
             .with_for_update(skip_locked=True))  # PostgreSQL row lock
    job = db.scalar(query)
    if job is None:
        db.rollback()
        return None
    job.status = "running"
    job.attempts += 1
    job.locked_by = worker_id
    job.locked_until = utcnow() + timedelta(seconds=LEASE_SECONDS)
    db.commit()
    return job


def _owned(job: Job):
    """Stops a stale worker from overwriting a job that was reassigned."""
    return (Job.id == job.id, Job.status == "running",
            Job.locked_by == job.locked_by, Job.attempts == job.attempts)


def _set(db: Session, job: Job, **values) -> bool:
    changed = db.execute(update(Job).where(*_owned(job)).values(**values)).rowcount
    db.commit()
    return changed == 1


def heartbeat(db: Session, job: Job) -> bool:
    return _set(db, job, locked_until=utcnow() + timedelta(seconds=LEASE_SECONDS))


def complete(db: Session, job: Job, result: dict) -> bool:
    return _set(db, job, status="succeeded", result=result, error=None)


def fail(db: Session, job: Job, error: str) -> bool:
    if job.attempts >= job.max_attempts:
        return _set(db, job, status="dead", error=error)
    delay = timedelta(seconds=2 ** job.attempts)  # exponential backoff
    return _set(db, job, status="queued", error=error, run_at=utcnow() + delay)
