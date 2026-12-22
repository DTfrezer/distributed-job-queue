import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import ai
from .db import Job, SessionLocal, init_db
from .handlers import HANDLERS


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Distributed Job Queue", lifespan=lifespan)


def get_db():
    with SessionLocal() as db:
        yield db


def require_key(x_api_key: str = Header(default="")):
    expected = os.getenv("API_KEY", "dev-key")
    if not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Invalid API key")


class JobIn(BaseModel):
    type: str
    payload: dict = Field(default_factory=dict)
    priority: int = Field(0, ge=0, le=10)
    max_attempts: int = Field(3, ge=1, le=10)
    idempotency_key: str | None = Field(None, min_length=1, max_length=100)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type: str
    status: str
    priority: int
    attempts: int
    max_attempts: int
    result: dict | None
    error: str | None
    created_at: datetime


def find_job(db: Session, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return job


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/jobs", response_model=JobOut, status_code=201,
          dependencies=[Depends(require_key)])
def submit(body: JobIn, response: Response, db: Session = Depends(get_db)):
    if body.type not in HANDLERS:
        raise HTTPException(422, f"Unknown job type. Use one of {list(HANDLERS)}")
    job = Job(**body.model_dump())
    db.add(job)
    try:
        db.commit()
    except IntegrityError:  # same idempotency key already stored
        db.rollback()
        response.status_code = 200
        return db.scalar(select(Job).where(
            Job.idempotency_key == body.idempotency_key))
    return job


@app.get("/jobs/{job_id}", response_model=JobOut,
         dependencies=[Depends(require_key)])
def status(job_id: int, db: Session = Depends(get_db)):
    return find_job(db, job_id)


@app.get("/stats", dependencies=[Depends(require_key)])
def stats(db: Session = Depends(get_db)):
    rows = db.execute(select(Job.status, func.count()).group_by(Job.status))
    return dict(rows.all())


@app.post("/jobs/{job_id}/diagnosis", dependencies=[Depends(require_key)])
def diagnosis(job_id: int, db: Session = Depends(get_db)):
    job = find_job(db, job_id)
    if not job.error:
        raise HTTPException(409, "Job has no error to diagnose")
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(503, "AI is not configured")
    try:
        return {"suggestion": ai.diagnose(job.type, job.error)}
    except httpx.HTTPError:
        raise HTTPException(502, "AI provider request failed")
