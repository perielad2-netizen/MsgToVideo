"""In-memory job store (concurrency-safe)."""
import re
import time
from pathlib import Path
from threading import Lock
from collections import defaultdict

from config import get_outputs_path

_jobs: dict[str, dict] = {}
_lock = Lock()
_rate: dict[str, list[float]] = defaultdict(list)
_rate_lock = Lock()


def sanitize_job_id(raw: str) -> str:
    if not raw or len(raw) > 64:
        raise ValueError("Invalid job_id")
    if not re.match(r"^[a-zA-Z0-9\-]+$", raw):
        raise ValueError("Invalid job_id characters")
    return raw


def create_job() -> str:
    import uuid
    job_id = str(uuid.uuid4()).replace("-", "")[:16]
    out_dir = get_outputs_path() / job_id
    out_dir.mkdir(parents=True, exist_ok=True)
    with _lock:
        _jobs[job_id] = {
            "status": "queued",
            "video_url": None,
            "error": None,
            "created_at": time.time(),
        }
    return job_id


def get_job(job_id: str) -> dict | None:
    with _lock:
        return _jobs.get(job_id)


def set_job_status(job_id: str, status: str, video_url: str | None = None, error: str | None = None) -> None:
    with _lock:
        if job_id in _jobs:
            _jobs[job_id]["status"] = status
            if video_url is not None:
                _jobs[job_id]["video_url"] = video_url
            if error is not None:
                _jobs[job_id]["error"] = error


def job_dir(job_id: str) -> Path:
    return get_outputs_path() / sanitize_job_id(job_id)


def rate_limit_check(ip: str, limit: int) -> bool:
    now = time.time()
    hour_ago = now - 3600
    with _rate_lock:
        _rate[ip] = [t for t in _rate[ip] if t > hour_ago]
        if len(_rate[ip]) >= limit:
            return False
        _rate[ip].append(now)
    return True
