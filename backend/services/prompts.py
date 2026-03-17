"""Build Sora prompt from the user's message so the video illustrates the message."""
from typing import Literal

Vibe = Literal[
    "romantic", "angry", "comedy", "action", "bloopers", "horror",
    "thriller", "cartoon", "dramatic", "sci-fi",
]

# Fallback if LLM fails: generic vibe-only scene
FALLBACK_PROMPTS: dict[str, str] = {
    "romantic": "A short cinematic scene, romantic mood. Medium shot, soft warm lighting. Elegant interior, gentle. No text on screen.",
    "angry": "A short cinematic scene, tense mood. Medium shot, harsh lighting. Someone frustrated in urban interior. No text on screen.",
    "comedy": "A short cinematic scene, light comedic mood. Medium shot, bright lighting. Exaggerated reaction, neutral setting. No text on screen.",
    "action": "A short cinematic action scene. Dynamic movement, medium or wide shot. Energetic, high contrast lighting. No text on screen.",
    "bloopers": "A short funny outtake-style scene. Medium shot, casual lighting. Someone fumbling or surprised, light humor. No text on screen.",
    "horror": "A short eerie cinematic scene. Dark, moody lighting, shadows. Unsettling atmosphere, medium shot. No text on screen.",
    "thriller": "A short suspenseful scene. Tense lighting, medium shot. Someone alert, uneasy. No text on screen.",
    "cartoon": "A short animated or cartoon-style scene. Bright colors, exaggerated expressions. Playful, medium shot. No text on screen.",
    "dramatic": "A short dramatic cinematic scene. Strong contrast, emotional. Medium shot, cinematic look. No text on screen.",
    "sci-fi": "A short sci-fi style scene. Cool tones, futuristic or otherworldly feel. Medium shot. No text on screen.",
}

SYSTEM_PROMPT = """You convert a short personal message (in any language) into ONE or TWO sentences in English that describe a 4-second cinematic video scene.

Rules:
- Describe only what we SEE: actions, setting, lighting, mood. The video will illustrate the situation or intention of the message.
- The person/character in the scene must be clearly {gender} (e.g. "A man...", "A woman...", "He...", "She...") so the video matches the voice gender.
- Examples: "I'm coming home, turn on the boiler" -> "A man hurrying into a home, then turning on a water heater in a small room. Warm domestic lighting, medium shot."
- No dialogue, no text on screen, no famous people or brands, no movie quotes.
- Camera: medium shot or wide. No close-ups of faces.
- Output ONLY the scene description, nothing else. One or two sentences max."""


def message_to_scene_prompt(message_text: str, vibe: Vibe, api_key: str, voice: str = "male") -> str:
    """
    Use GPT to turn the user's message into a Sora-ready scene description (in English).
    voice is 'male' or 'female' so the scene describes a person matching the TTS voice.
    """
    message_text = (message_text or "").strip()
    if not message_text:
        base = FALLBACK_PROMPTS.get(vibe, FALLBACK_PROMPTS["comedy"])
        return _append_gender_to_prompt(base, voice)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        gender = "male" if voice == "male" else "female"
        system = SYSTEM_PROMPT.format(gender=gender)
        vibe_instruction = {
            "romantic": "Style: soft, warm, romantic lighting and mood.",
            "angry": "Style: tense, harsh lighting, dramatic mood.",
            "comedy": "Style: bright, light, slightly comedic tone.",
            "action": "Style: dynamic, high energy, action movie feel.",
            "bloopers": "Style: casual, funny outtake, light humor.",
            "horror": "Style: dark, eerie, unsettling atmosphere.",
            "thriller": "Style: suspenseful, tense, gripping.",
            "cartoon": "Style: animated/cartoon-like, playful, bright.",
            "dramatic": "Style: emotional, strong contrast, cinematic.",
            "sci-fi": "Style: futuristic, cool tones, otherworldly.",
        }.get(vibe, "")
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system + " " + vibe_instruction},
                {"role": "user", "content": message_text},
            ],
            max_tokens=150,
        )
        scene = (response.choices[0].message.content or "").strip()
        if scene and len(scene) > 20:
            return scene
    except Exception:
        pass
    base = FALLBACK_PROMPTS.get(vibe, FALLBACK_PROMPTS["comedy"])
    return _append_gender_to_prompt(base, voice)


def _append_gender_to_prompt(prompt: str, voice: str) -> str:
    """Append gender so Sora generates a person matching the voice."""
    if voice == "female":
        return prompt.rstrip() + " The person in the scene is a woman."
    return prompt.rstrip() + " The person in the scene is a man."


def build_sora_prompt(vibe: Vibe, message_text: str, api_key: str = "", voice: str = "male") -> str:
    """
    Build the Sora prompt from the message so the video illustrates the message.
    voice ('male' or 'female') ensures the scene describes a person matching the TTS voice.
    """
    if api_key:
        return message_to_scene_prompt(message_text, vibe, api_key, voice=voice)
    base = FALLBACK_PROMPTS.get(vibe, FALLBACK_PROMPTS["comedy"])
    return _append_gender_to_prompt(base, voice)
