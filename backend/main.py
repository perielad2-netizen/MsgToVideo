"""
Text → AI Video Reaction. FastAPI backend: Sora (OpenAI Videos API) + TTS + FFmpeg mux.
"""
import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, Form, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from config import Settings, get_outputs_path
from schemas import GenerateResponse, StatusResponse
from jobs import (
    create_job,
    get_job,
    set_job_status,
    job_dir,
    sanitize_job_id,
    rate_limit_check,
)
from services.prompts import build_sora_prompt
from services.sora_video import create_video, wait_for_completion, download_video
from services.tts_openai import tts_generate
from services.mux_ffmpeg import overlay_subtitle, mux_video_audio
from services.subtitles import render_subtitle_png
from services.reference_image import save_reference_image

ALLOWED_VIBES = [
    "romantic", "angry", "comedy", "action", "bloopers", "horror",
    "thriller", "cartoon", "dramatic", "sci-fi",
]
PRICE_PER_SEC_ESTIMATE = 0.10  # optional dry-run header
MAX_REFERENCE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB for optional portrait photo


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_outputs_path().mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(title="Text → AI Video Reaction", lifespan=lifespan)


def _run_job(
    job_id: str,
    text: str,
    vibe: str,
    duration_sec: int,
    voice: str = "male",
    reference_path: Path | None = None,
) -> None:
    log.info("Background job %s started (reference=%s)", job_id, "yes" if reference_path else "no")
    settings = Settings()
    out = job_dir(job_id)
    sora_mp4 = out / "sora.mp4"
    tts_path = out / "tts.mp3"
    final_mp4 = out / "final.mp4"
    try:
        set_job_status(job_id, "running")
        log.info("Job %s: building scene prompt from message (LLM, voice=%s)...", job_id, voice)
        prompt = build_sora_prompt(vibe, text, (settings.openai_api_key or "").strip(), voice=voice)
        log.info("Job %s: Sora prompt ready (%d chars), calling Sora...", job_id, len(prompt))
        job = create_video(prompt, settings, reference_image_path=reference_path)
        video_id = job.get("id")
        if not video_id:
            raise RuntimeError("No video id in Sora response")
        log.info("Job %s: waiting for Sora to complete (may take a few minutes)...", job_id)
        wait_for_completion(video_id, settings)
        log.info("Job %s: downloading Sora MP4...", job_id)
        download_video(video_id, sora_mp4, settings)
        log.info("Job %s: generating TTS (voice=%s)...", job_id, voice)
        tts_generate(text, tts_path, settings, voice=voice)
        log.info("Job %s: burning subtitles and muxing...", job_id)
        subtitle_png = out / "subtitle.png"
        render_subtitle_png(text, subtitle_png, float(duration_sec))
        with_subs_mp4 = out / "with_subs.mp4"
        overlay_subtitle(sora_mp4, subtitle_png, with_subs_mp4, float(duration_sec))
        mux_video_audio(with_subs_mp4, tts_path, final_mp4, float(duration_sec))
        set_job_status(job_id, "done", video_url=f"/static/{job_id}/final.mp4")
        log.info("Job %s: done", job_id)
    except Exception as e:
        log.exception("Job %s failed: %s", job_id, e)
        msg = str(e)
        if "path" in msg.lower() or "file" in msg.lower():
            msg = "Video or audio step failed. Check logs."
        set_job_status(job_id, "error", error=msg)


@app.post("/api/generate", response_model=GenerateResponse)
async def api_generate(
    request: Request,
    background_tasks: BackgroundTasks,
    text: str = Form(...),
    vibe: str = Form(...),
    voice: str = Form("male"),
    duration_sec: int = Form(4),
    photo: UploadFile | None = File(None),
):
    log.info("POST /api/generate received (photo=%s)", photo.filename if photo else None)
    settings = Settings()
    if not settings.openai_api_key:
        raise HTTPException(503, detail="OPENAI_API_KEY is not set")
    if vibe not in ALLOWED_VIBES:
        raise HTTPException(400, detail="Invalid vibe")
    text_clean = (text or "").strip()
    if not text_clean:
        raise HTTPException(400, detail="Text is required")
    if len(text_clean) > settings.max_text_length:
        raise HTTPException(400, detail=f"Text max {settings.max_text_length} characters")

    ip = request.client.host if request.client else "unknown"
    if not rate_limit_check(ip, settings.rate_limit_per_hour):
        raise HTTPException(429, detail="Rate limit exceeded. Max 5 generations per hour.")

    job_id = create_job()
    out = job_dir(job_id)
    reference_path = None
    if photo and photo.filename:
        content = await photo.read()
        if len(content) > MAX_REFERENCE_SIZE_BYTES:
            raise HTTPException(400, detail="Photo too large (max 10 MB)")
        ct = (photo.content_type or "").lower()
        if not ct.startswith("image/"):
            raise HTTPException(400, detail="Photo must be an image (JPEG, PNG, or WebP)")
        try:
            reference_path = save_reference_image(content, out / "reference.png")
        except Exception as e:
            log.warning("Could not process reference image: %s", e)
            reference_path = None

    log.info("Job %s created, queuing background task", job_id)
    background_tasks.add_task(
        _run_job, job_id, text_clean, vibe, duration_sec, voice, reference_path
    )
    estimate = duration_sec * PRICE_PER_SEC_ESTIMATE
    return JSONResponse(
        content={"job_id": job_id},
        headers={"X-Estimate-Cost-USD": str(round(estimate, 2))},
    )


@app.get("/api/status/{job_id}", response_model=StatusResponse)
def api_status(job_id: str):
    try:
        jid = sanitize_job_id(job_id)
    except ValueError:
        raise HTTPException(400, detail="Invalid job_id")
    data = get_job(jid)
    if not data:
        raise HTTPException(404, detail="Job not found")
    return StatusResponse(
        job_id=jid,
        status=data["status"],
        video_url=data.get("video_url"),
        error=data.get("error"),
    )


@app.get("/api/video/{job_id}")
def api_video(job_id: str):
    try:
        jid = sanitize_job_id(job_id)
    except ValueError:
        raise HTTPException(400, detail="Invalid job_id")
    out = job_dir(jid)
    fp = out / "final.mp4"
    if not fp.exists():
        raise HTTPException(404, detail="Video not ready or not found")
    return FileResponse(fp, media_type="video/mp4", filename="video.mp4")


outputs_path = get_outputs_path()
outputs_path.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(outputs_path)), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
