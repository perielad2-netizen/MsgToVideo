# Text → AI Video Reaction (MVP)

Local MVP: type a message, choose a vibe → **AI-generated video** (OpenAI Sora) + **TTS** of your exact text → playable MP4 in the browser.

## What it does

- **Frontend:** Text input, vibe dropdown (Romantic / Angry / Comedy), 4 s duration (Sora minimum), “Generate AI Video”.
- **Backend:** Calls **OpenAI Sora** (Videos API) to create a 4 s reaction-style clip, **OpenAI TTS** for the exact message, then **FFmpeg** muxes video + audio into `final.mp4` (full 4 s).
- **Output:** Job status (queued → running → done/error), then HTML5 video player + download.

## Quick start

1. **Backend** (terminal 1)

   ```bash
   cd mvp-ai-video/backend
   python -m venv .venv
   .venv\Scripts\activate    # Windows
   pip install -r requirements.txt
   ```
   Create `backend/.env` with `OPENAI_API_KEY=sk-...` (required for Sora + TTS).  
   Install [FFmpeg](https://ffmpeg.org/download.html) and ensure it’s on PATH.

   ```bash
   uvicorn main:app --reload --port 8000
   ```

2. **Frontend** (terminal 2)

   ```bash
   cd mvp-ai-video/frontend
   npm install
   npm run dev
   ```

3. Open **http://localhost:5173**, enter a message, choose vibe and duration, click **Generate AI Video**.  
   Generation can take a few minutes; the page polls status every 1 s.

## Repo layout

```
mvp-ai-video/
  backend/       FastAPI, Sora, TTS, FFmpeg mux
  frontend/      React + Vite + TypeScript
  README.md      this file
```

See `backend/README.md` and `frontend/README.md` for details.

## Requirements and limits

- **OpenAI:** API key with access to **Sora (Videos API)** and **TTS**. Sora is in limited preview; ensure your account has access.
- **FFmpeg:** Used only to combine Sora’s MP4 with TTS audio and trim to 2–3 s.
- **Rate limit:** 5 generations per hour per IP.
- **Duration:** Full 4 s (Sora minimum; no trimming).

## Troubleshooting

| Issue | Action |
|-------|--------|
| “OPENAI_API_KEY is not set” | Add `OPENAI_API_KEY` to `backend/.env`. |
| “Video generation failed” / 403 | Confirm your OpenAI account has Sora API access. |
| “Rate limit exceeded” | Wait or adjust `rate_limit_per_hour` in backend config. |
| Proxy/connection errors | Frontend proxies to `127.0.0.1:8000`; ensure backend runs there. |
