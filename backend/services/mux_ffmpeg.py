"""FFmpeg: overlay subtitle PNG on video; mux video + TTS audio into final.mp4."""
import subprocess
from pathlib import Path


def overlay_subtitle(
    video_path: Path,
    subtitle_png_path: Path,
    output_path: Path,
    duration_sec: float,
) -> None:
    """Overlay subtitle PNG on video. Output same duration."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(subtitle_png_path),
        "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto",
        "-t", str(duration_sec),
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-an",
        str(output_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "")[-500:]
        raise RuntimeError(f"FFmpeg overlay failed: {err}")


def mux_video_audio(
    video_path: Path,
    audio_path: Path,
    output_path: Path,
    duration_sec: float,
) -> None:
    """
    Mux video + audio into final MP4. Output length = duration_sec (full 4 sec).
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-t", str(duration_sec),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        str(output_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "")[-500:]
        raise RuntimeError(f"FFmpeg mux failed: {err}")
