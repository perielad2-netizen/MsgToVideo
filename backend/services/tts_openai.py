"""OpenAI TTS: generate audio for EXACT user text (verbatim). Save as MP3."""
from pathlib import Path
from config import Settings

# OpenAI voice names: male -> onyx (deep) / echo (warmer); female -> nova / shimmer
OPENAI_VOICE_MALE = "onyx"
OPENAI_VOICE_FEMALE = "nova"


def tts_generate(text: str, output_path: Path, settings: Settings, voice: str = "male") -> None:
    """Generate TTS for exact text; save to output_path. voice is 'male' or 'female'."""
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required for TTS")
    from openai import OpenAI
    client = OpenAI(api_key=settings.openai_api_key, base_url=settings.openai_base_url or None)
    openai_voice = OPENAI_VOICE_MALE if voice == "male" else OPENAI_VOICE_FEMALE
    response = client.audio.speech.create(
        model="tts-1",
        voice=openai_voice,
        input=text,
    )
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    response.write_to_file(str(output_path))
