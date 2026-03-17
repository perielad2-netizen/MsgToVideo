import { useState, useRef, useEffect } from "react";
import { apiGenerate, type Vibe, type Voice } from "../api";

const VIBES: { value: Vibe; label: string }[] = [
  { value: "romantic", label: "Romantic" },
  { value: "angry", label: "Angry" },
  { value: "comedy", label: "Comedy" },
  { value: "action", label: "Action" },
  { value: "bloopers", label: "Bloopers" },
  { value: "horror", label: "Horror" },
  { value: "thriller", label: "Thriller" },
  { value: "cartoon", label: "Cartoon" },
  { value: "dramatic", label: "Dramatic" },
  { value: "sci-fi", label: "Sci-Fi" },
];

interface GeneratorFormProps {
  onGenerate: (jobId: string) => void;
  busy: boolean;
}

export function GeneratorForm({ onGenerate, busy }: GeneratorFormProps) {
  const [text, setText] = useState("");
  const [vibe, setVibe] = useState<Vibe>("comedy");
  const [voice, setVoice] = useState<Voice>("male");
  const durationSec = 4;  // Sora minimum; we use full 4 sec
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setCameraActive(false);
    setCameraError(null);
  };

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  useEffect(() => {
    if (cameraActive && streamRef.current && videoRef.current) {
      videoRef.current.srcObject = streamRef.current;
    }
  }, [cameraActive]);

  const startCamera = async () => {
    setCameraError(null);
    setPhotoFile(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      streamRef.current = stream;
      setCameraActive(true);
    } catch (err) {
      setCameraError(err instanceof Error ? err.message : "Could not access camera");
    }
  };

  const captureFromCamera = () => {
    const video = videoRef.current;
    if (!video || !streamRef.current || video.readyState < 2) return;
    const w = video.videoWidth;
    const h = video.videoHeight;
    if (w === 0 || h === 0) return;
    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (!blob) return;
        const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
        setPhotoFile(file);
        stopCamera();
      },
      "image/jpeg",
      0.9
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const trimmed = text.trim();
    if (!trimmed) {
      setError("Please enter a message.");
      return;
    }
    if (trimmed.length > 100) {
      setError("Message must be 100 characters or less (fits ~4 sec).");
      return;
    }
    try {
      const res = await apiGenerate({
        text: trimmed,
        vibe,
        voice,
        duration_sec: durationSec,
        photo: photoFile || undefined,
      });
      onGenerate(res.job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    }
  };

  return (
    <form onSubmit={handleSubmit} style={{ marginBottom: "1.5rem" }}>
      <label style={{ display: "block", marginBottom: "0.5rem", fontWeight: 500 }}>Message</label>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Your message (max 100 characters, ~4 sec)"
        maxLength={101}
        rows={3}
        disabled={busy}
        style={{
          width: "100%",
          padding: "0.75rem",
          borderRadius: "8px",
          border: "1px solid #3f3f46",
          background: "#18181b",
          color: "#e4e4e7",
          resize: "vertical",
          fontSize: "1rem",
        }}
      />
      <div style={{ marginTop: "0.5rem", fontSize: "0.8rem", color: "#71717a" }}>{text.length}/100</div>

      <label style={{ display: "block", marginTop: "1rem", marginBottom: "0.5rem", fontWeight: 500 }}>Vibe</label>
      <select
        value={vibe}
        onChange={(e) => setVibe(e.target.value as Vibe)}
        disabled={busy}
        style={{
          padding: "0.5rem 1rem",
          borderRadius: "8px",
          border: "1px solid #3f3f46",
          background: "#27272a",
          color: "#e4e4e7",
          fontSize: "1rem",
        }}
      >
        {VIBES.map((v) => (
          <option key={v.value} value={v.value}>{v.label}</option>
        ))}
      </select>

      <label style={{ display: "block", marginTop: "1rem", marginBottom: "0.5rem", fontWeight: 500 }}>Voice</label>
      <select
        value={voice}
        onChange={(e) => setVoice(e.target.value as Voice)}
        disabled={busy}
        style={{
          padding: "0.5rem 1rem",
          borderRadius: "8px",
          border: "1px solid #3f3f46",
          background: "#27272a",
          color: "#e4e4e7",
          fontSize: "1rem",
        }}
      >
        <option value="male">Male</option>
        <option value="female">Female</option>
      </select>

      <label style={{ display: "block", marginTop: "1rem", marginBottom: "0.5rem", fontWeight: 500 }}>
        Optional: your photo (portrait)
      </label>
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center", marginTop: "0.25rem" }}>
        <button
          type="button"
          onClick={cameraActive ? stopCamera : startCamera}
          disabled={busy}
          style={{
            padding: "0.5rem 0.75rem",
            borderRadius: "8px",
            border: "1px solid #3f3f46",
            background: cameraActive ? "#7f1d1d" : "#27272a",
            color: "#e4e4e7",
            cursor: busy ? "not-allowed" : "pointer",
            fontSize: "0.9rem",
          }}
        >
          {cameraActive ? "Stop camera" : "Use camera"}
        </button>
        <span style={{ fontSize: "0.9rem", color: "#71717a" }}>or</span>
        <label style={{ fontSize: "0.9rem", color: "#e4e4e7", cursor: busy ? "not-allowed" : "pointer" }}>
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => {
              setPhotoFile(e.target.files?.[0] ?? null);
              if (cameraActive) stopCamera();
            }}
            disabled={busy}
            style={{ marginRight: "0.25rem" }}
          />
          Upload file
        </label>
      </div>
      {cameraActive && (
        <div style={{ marginTop: "0.75rem" }}>
          <video
            ref={videoRef}
            autoPlay
            playsInline
            muted
            style={{
              display: "block",
              width: "100%",
              maxWidth: 320,
              borderRadius: "8px",
              background: "#18181b",
              border: "1px solid #3f3f46",
            }}
          />
          <button
            type="button"
            onClick={captureFromCamera}
            disabled={busy}
            style={{
              marginTop: "0.5rem",
              padding: "0.5rem 1rem",
              borderRadius: "8px",
              border: "none",
              background: "#6366f1",
              color: "#fff",
              cursor: busy ? "not-allowed" : "pointer",
              fontSize: "0.9rem",
            }}
          >
            Capture photo
          </button>
        </div>
      )}
      {cameraError && (
        <div style={{ marginTop: "0.5rem", fontSize: "0.85rem", color: "#fca5a5" }}>{cameraError}</div>
      )}
      {photoFile && !cameraActive && (
        <div style={{ marginTop: "0.5rem", fontSize: "0.85rem", color: "#a5f3fc" }}>
          Photo selected: {photoFile.name}
        </div>
      )}
      <div style={{ marginTop: "0.25rem", fontSize: "0.8rem", color: "#71717a" }}>
        Upload or capture a portrait so the video can match you. Max 10 MB. Images with faces may be rejected by the AI; we’ll fall back to no reference.
      </div>

      <div style={{ marginTop: "1rem", fontSize: "0.9rem", color: "#71717a" }}>
        Duration: 4 seconds (Sora minimum)
      </div>

      {error && (
        <div
          style={{
            marginTop: "1rem",
            padding: "0.75rem",
            borderRadius: "8px",
            background: "#450a0a",
            color: "#fca5a5",
            fontSize: "0.9rem",
          }}
        >
          {error}
        </div>
      )}

      <button
        type="submit"
        disabled={busy}
        style={{
          marginTop: "1.25rem",
          padding: "0.75rem 1.5rem",
          borderRadius: "8px",
          border: "none",
          background: busy ? "#3f3f46" : "#6366f1",
          color: "#fff",
          fontWeight: 600,
          cursor: busy ? "not-allowed" : "pointer",
          fontSize: "1rem",
        }}
      >
        {busy ? "Generating…" : "Generate AI Video"}
      </button>
    </form>
  );
}
