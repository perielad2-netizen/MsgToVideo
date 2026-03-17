"""
OpenAI Sora Videos API: create job, poll until completed, download MP4.
Uses REST API (POST /v1/videos, GET /v1/videos/{id}, GET /v1/videos/{id}/content).
Supports optional input_reference image (e.g. portrait); falls back to no reference if rejected.
"""
import logging
import time
import requests
from pathlib import Path
from config import Settings

log = logging.getLogger(__name__)
BASE = "https://api.openai.com/v1"
DEFAULT_POLL_INTERVAL = 15
MAX_POLL_WAIT = 600  # 10 min
MAX_RETRIES = 1
STATUS_REQUEST_TIMEOUT = 90  # status poll can be slow when API is busy
STATUS_POLL_RETRIES = 3  # retry same poll on read/connect timeout
MAX_REFERENCE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def create_video(prompt: str, settings: Settings, reference_image_path: Path | None = None) -> dict:
    """
    POST /v1/videos. Returns job dict with id, status, etc.
    If reference_image_path is set, sends multipart with input_reference; on 4xx (e.g. face policy)
    retries once without reference.
    """
    url = f"{BASE}/videos"
    if settings.openai_base_url:
        base = settings.openai_base_url.rstrip("/")
        url = f"{base}/v1/videos"
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    data = {
        "prompt": prompt,
        "model": settings.sora_model,
        "size": settings.sora_size,
        "seconds": str(settings.sora_seconds_request),
    }
    use_reference = reference_image_path is not None and reference_image_path.is_file()
    r = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            if use_reference:
                with open(reference_image_path, "rb") as f:
                    files = {"input_reference": (reference_image_path.name, f, "image/png")}
                    r = requests.post(url, data=data, files=files, headers=headers, timeout=90)
            else:
                headers_send = {**headers, "Content-Type": "application/json"}
                r = requests.post(url, json=data, headers=headers_send, timeout=90)
            r.raise_for_status()
            return r.json()
        except requests.exceptions.RequestException as e:
            r = getattr(e, "response", r)
            if use_reference and r is not None and 400 <= r.status_code < 500:
                log.warning("Sora rejected request with reference image (e.g. face policy), retrying without")
                use_reference = False
                continue
            if attempt == MAX_RETRIES:
                raise RuntimeError(_user_message(e, r)) from e
            time.sleep(2)
    raise RuntimeError("Video creation failed")


def get_video_status(video_id: str, settings: Settings, timeout: int = STATUS_REQUEST_TIMEOUT) -> dict:
    """GET /v1/videos/{id}. Returns job with status, progress, error."""
    url = f"{BASE}/videos/{video_id}"
    if settings.openai_base_url:
        base = settings.openai_base_url.rstrip("/")
        url = f"{base}/v1/videos/{video_id}"
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()


def wait_for_completion(video_id: str, settings: Settings, poll_interval: int = DEFAULT_POLL_INTERVAL) -> None:
    """Poll until status is completed or failed; raise on failure. Retries on read/connect timeout."""
    deadline = time.time() + MAX_POLL_WAIT
    while time.time() < deadline:
        job = None
        for attempt in range(STATUS_POLL_RETRIES):
            try:
                job = get_video_status(video_id, settings)
                break
            except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectTimeout) as e:
                if attempt == STATUS_POLL_RETRIES - 1:
                    raise RuntimeError(f"API read timeout while checking video status: {e}") from e
                log.warning("Status poll timeout (attempt %s/%s), retrying in 5s...", attempt + 1, STATUS_POLL_RETRIES)
                time.sleep(5)
        if job is None:
            continue
        status = job.get("status")
        if status == "completed":
            return
        if status == "failed":
            err = job.get("error") or {}
            msg = err.get("message", "Video generation failed")
            raise RuntimeError(msg)
        time.sleep(poll_interval)
    raise RuntimeError("Video generation timed out")


def download_video(video_id: str, save_path: Path, settings: Settings) -> None:
    """GET /v1/videos/{id}/content -> save MP4."""
    url = f"{BASE}/videos/{video_id}/content"
    if settings.openai_base_url:
        base = settings.openai_base_url.rstrip("/")
        url = f"{base}/v1/videos/{video_id}/content"
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    r = requests.get(url, headers=headers, timeout=120, stream=True)
    r.raise_for_status()
    save_path.parent.mkdir(parents=True, exist_ok=True)
    with open(save_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=65536):
            f.write(chunk)


def _user_message(e: Exception, r: requests.Response | None) -> str:
    if r is None:
        return str(e)
    try:
        data = r.json()
        err = data.get("error", data)
        msg = err.get("message", err) if isinstance(err, dict) else str(err)
        return msg or r.text or str(e)
    except Exception:
        return r.text or str(e)
