import { useState, useEffect } from "react";
import { apiStatus, videoUrl, downloadUrl } from "../api";

interface VideoPlayerProps {
  jobId: string;
  onRegenerate: () => void;
}

export function VideoPlayer({ jobId, onRegenerate }: VideoPlayerProps) {
  const [status, setStatus] = useState<string>("");
  const [show, setShow] = useState(false);

  useEffect(() => {
    const check = async () => {
      try {
        const res = await apiStatus(jobId);
        setStatus(res.status);
        if (res.status === "done") setShow(true);
        if (res.status === "error") setShow(false);
      } catch {
        setShow(false);
      }
    };
    check();
    const id = setInterval(check, 1000);
    return () => clearInterval(id);
  }, [jobId]);

  if (status !== "done" || !show) return null;

  return (
    <div style={{ marginTop: "1rem", padding: "1rem", borderRadius: "8px", background: "#18181b", border: "1px solid #3f3f46" }}>
      <div style={{ marginBottom: "0.75rem", fontWeight: 600 }}>Your video</div>
      <video
        src={videoUrl(jobId)}
        controls
        style={{ width: "100%", borderRadius: "8px", background: "#000" }}
      />
      <div style={{ marginTop: "0.75rem", display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
        <a
          href={downloadUrl(jobId)}
          download="ai-video.mp4"
          style={{
            padding: "0.5rem 1rem",
            borderRadius: "6px",
            background: "#6366f1",
            color: "#fff",
            textDecoration: "none",
            fontWeight: 500,
            fontSize: "0.9rem",
          }}
        >
          Download MP4
        </a>
        <button
          type="button"
          onClick={onRegenerate}
          style={{
            padding: "0.5rem 1rem",
            borderRadius: "6px",
            border: "1px solid #3f3f46",
            background: "#27272a",
            color: "#e4e4e7",
            cursor: "pointer",
            fontSize: "0.9rem",
          }}
        >
          Regenerate
        </button>
      </div>
    </div>
  );
}
