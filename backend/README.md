# Text → AI Video Reaction — Backend

FastAPI backend: **OpenAI Sora** (Videos API) for AI video + **OpenAI TTS** for voice + **FFmpeg** to mux into final MP4.

## Requirements

- Python 3.11+
- **FFmpeg** on PATH (used only to mux Sora video + TTS audio)
- **OpenAI API key** with access to Sora (Videos API) and TTS

## Setup

1. **Virtualenv and deps**

   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   # source .venv/bin/activate  # macOS/Linux
   pip install -r requirements.txt
   ```

2. **Environment**

   Copy `.env.example` to `.env` and set:

   ```
   OPENAI_API_KEY=sk-your-key
   ```

   Optionally set `OPENAI_BASE_URL` if you use a proxy.

3. **FFmpeg**

   - Windows: `winget install FFmpeg` or [ffmpeg.org](https://ffmpeg.org/download.html)
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg` (or equivalent)

4. **Run**

   ```bash
   uvicorn main:app --reload --port 8000
   ```

   API: http://localhost:8000  
   Docs: http://localhost:8000/docs

## Endpoints

- `POST /api/generate` — body: `{ "text", "vibe", "duration_sec" }` → `{ "job_id" }` (optional header: `X-Estimate-Cost-USD`)
- `GET /api/status/{job_id}` — `status`, `video_url`, `error`
- `GET /api/video/{job_id}` — download final MP4
- `GET /static/{job_id}/final.mp4` — stream MP4

## Cost and limits

- Duration is the full 4 seconds (Sora minimum; no trimming).
- Rate limit: 5 generations per hour per IP (in-memory).
- Sora may take several minutes per job; the app polls until completed or failed.
