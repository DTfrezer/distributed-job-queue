from datetime import timedelta

from app import queue
from app.db import Job, SessionLocal, utcnow
from app.worker import run_once


def submit(client, **body):
    return client.post("/jobs", json={"type": "echo", **body})


def test_job_succeeds(client):
    job = submit(client, type="word_count", payload={"text": "a b c"}).json()
    assert run_once("w1")
    done = client.get(f"/jobs/{job['id']}").json()
    assert done["status"] == "succeeded"
    assert done["result"] == {"words": 3}


def test_idempotency_key_prevents_duplicates(client):
    first = submit(client, idempotency_key="k1")
    second = submit(client, idempotency_key="k1")
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["id"] == second.json()["id"]


def test_priority_order(client):
    submit(client)
    urgent = submit(client, priority=5).json()
    with SessionLocal() as db:
        assert queue.claim(db, "w1").id == urgent["id"]


def test_retry_then_dead(client):
    job = submit(client, type="fail", max_attempts=2).json()
    run_once("w1")
    assert client.get(f"/jobs/{job['id']}").json()["status"] == "queued"
    with SessionLocal() as db:  # skip the backoff wait
        db.get(Job, job["id"]).run_at = utcnow()
        db.commit()
    run_once("w1")
    assert client.get(f"/jobs/{job['id']}").json()["status"] == "dead"


def test_crashed_worker_is_recovered_and_fenced(client):
    submit(client)
    with SessionLocal() as db:
        stale = queue.claim(db, "crashed")
    with SessionLocal() as db:
        db.get(Job, stale.id).locked_until = utcnow() - timedelta(seconds=1)
        db.commit()
    with SessionLocal() as db:
        fresh = queue.claim(db, "w2")
        assert fresh.id == stale.id and fresh.attempts == 2
        assert not queue.complete(db, stale, {})


def test_auth_and_validation(client):
    assert client.get("/stats", headers={"X-API-Key": "bad"}).status_code == 401
    assert submit(client, type="nope").status_code == 422
    assert client.get("/jobs/999").status_code == 404
