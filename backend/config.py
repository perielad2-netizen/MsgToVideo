"""Application configuration."""
import os
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _env_path() -> Path:
    return Path(__file__).resolve().parent / ".env"


def _load_env_file() -> None:
    env_path = _env_path()
    if not env_path.exists():
        return
    try:
        with open(env_path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip().replace("\r", "")
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip().replace("\r", "")
                value = value.strip().replace("\r", "").strip('"').strip("'")
                if key:
                    os.environ[key] = value
    except OSError:
        pass


_load_env_file()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_env_path()),
        env_file_encoding="utf-8-sig",
        extra="ignore",
    )

    openai_api_key: str = ""

    @model_validator(mode="after")
    def _openai_key_fallback(self) -> "Settings":
        if not (self.openai_api_key or "").strip():
            self.openai_api_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
        return self
    openai_base_url: str | None = None  # optional override
    max_text_length: int = 100  # fits ~4 sec video
    default_duration_sec: int = 4
    min_duration_sec: int = 4
    max_duration_sec: int = 4
    rate_limit_per_hour: int = 5
    sora_model: str = "sora-2"
    sora_size: str = "1280x720"
    sora_seconds_request: int = 4  # Sora minimum; we use full 4 sec (no trim)
    outputs_dir: str = "outputs"


def get_outputs_path() -> Path:
    base = Path(__file__).resolve().parent
    return base / "outputs"
