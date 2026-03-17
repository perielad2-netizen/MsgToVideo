import { useState, useCallback } from "react";
import { GeneratorForm } from "./components/GeneratorForm";
import { JobStatus } from "./components/JobStatus";
import { VideoPlayer } from "./components/VideoPlayer";

export default function App() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const onGenerate = useCallback((id: string) => {
    setJobId(id);
    setBusy(true);
  }, []);

  const onDoneOrError = useCallback(() => setBusy(false), []);
  const onRegenerate = useCallback(() => setJobId(null), []);

  return (
    <div>
      <header style={{ marginBottom: "1.5rem" }}>
        <h1 style={{ margin: 0, fontSize: "1.5rem", fontWeight: 600 }}>
          Text → AI Video Reaction
        </h1>
        <p style={{ margin: "0.25rem 0 0", color: "#71717a", fontSize: "0.9rem" }}>
          Enter a message (max 100 chars), choose a vibe. We generate an AI video (Sora) and add your message as voice. Voice supports any language (e.g. Hebrew); non-English may have a slight accent.
        </p>
      </header>
      <GeneratorForm onGenerate={onGenerate} busy={busy} />
      {jobId && (
        <>
          <JobStatus jobId={jobId} onDoneOrError={onDoneOrError} />
          <VideoPlayer jobId={jobId} onRegenerate={onRegenerate} />
        </>
      )}
    </div>
  );
}
