import { useEffect, useState } from "react";
import { apiStatus, type StatusResponse, type JobStatus } from "../api";

const POLL_MS = 1000;

interface JobStatusProps {
  jobId: string;
  onDoneOrError: () => void;
}

export function JobStatus({ jobId, onDoneOrError }: JobStatusProps) {
  const [data, setData] = useState<StatusResponse | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const poll = async () => {
      try {
        const res = await apiStatus(jobId);
        if (cancelled) return;
        setData(res);
        setFetchError(null);
        if (res.status === "done" || res.status === "error") onDoneOrError();
      } catch (err) {
        if (cancelled) return;
        setFetchError(err instanceof Error ? err.message : "Failed to get status");
      }
    };
    poll();
    const id = setInterval(poll, POLL_MS);
    return () => { cancelled = true; clearInterval(id); };
  }, [jobId, onDoneOrError]);

  if (fetchError) {
    return (
      <div style={{ padding: "1rem", borderRadius: "8px", background: "#450a0a", color: "#fca5a5", marginBottom: "1rem" }}>
        {fetchError}
      </div>
    );
  }
  if (!data) return <div style={{ marginBottom: "1rem", color: "#71717a" }}>Checking status…</div>;

  const labels: Record<JobStatus, string> = {
    queued: "Queued",
    running: "Generating AI video…",
    done: "Done",
    error: "Error",
  };
  return (
    <div
      style={{
        padding: "1rem",
        borderRadius: "8px",
        background: data.status === "error" ? "#450a0a" : "#18181b",
        border: "1px solid #3f3f46",
        marginBottom: "1rem",
      }}
    >
      <span style={{ fontWeight: 600 }}>{labels[data.status]}</span>
      {data.status === "error" && data.error && (
        <p style={{ margin: "0.5rem 0 0", color: "#fca5a5", fontSize: "0.9rem" }}>{data.error}</p>
      )}
    </div>
  );
}
