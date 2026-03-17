const API_BASE = "";

export type Vibe =
  | "romantic" | "angry" | "comedy" | "action" | "bloopers" | "horror"
  | "thriller" | "cartoon" | "dramatic" | "sci-fi";

export type Voice = "male" | "female";

export interface GenerateRequest {
  text: string;
  vibe: Vibe;
  voice?: Voice;
  duration_sec?: number;
  /** Optional portrait/selfie image for Sora input_reference (may be rejected by policy). */
  photo?: File | null;
}

export interface GenerateResponse {
  job_id: string;
}

export type JobStatus = "queued" | "running" | "done" | "error";

export interface StatusResponse {
  job_id: string;
  status: JobStatus;
  video_url?: string;
  error?: string;
}

const GENERATE_TIMEOUT_MS = 90_000; // 90s - backend should return job_id quickly; if not, server may be stuck

export async function apiGenerate(body: GenerateRequest): Promise<GenerateResponse> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), GENERATE_TIMEOUT_MS);
  try {
    const form = new FormData();
    form.append("text", body.text);
    form.append("vibe", body.vibe);
    form.append("voice", body.voice ?? "male");
    form.append("duration_sec", String(body.duration_sec ?? 4));
    if (body.photo) {
      form.append("photo", body.photo, body.photo.name || "photo");
    }
    const res = await fetch(`${API_BASE}/api/generate`, {
      method: "POST",
      body: form,
      signal: controller.signal,
    });
    clearTimeout(timeoutId);
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || "Generate failed");
    }
    return res.json();
  } catch (err) {
    clearTimeout(timeoutId);
    if (err instanceof Error) {
      if (err.name === "AbortError") {
        throw new Error(
          "Request timed out. The server did not respond in time. Check that the backend is running on port 8000 and check its terminal for errors."
        );
      }
      throw err;
    }
    throw new Error("Something went wrong.");
  }
}

export async function apiStatus(jobId: string): Promise<StatusResponse> {
  const res = await fetch(`${API_BASE}/api/status/${jobId}`);
  if (!res.ok) {
    if (res.status === 404) throw new Error("Job not found");
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Status failed");
  }
  return res.json();
}

export function videoUrl(jobId: string): string {
  return `${API_BASE}/static/${jobId}/final.mp4`;
}

export function downloadUrl(jobId: string): string {
  return `${API_BASE}/api/video/${jobId}`;
}
