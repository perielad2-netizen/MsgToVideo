"""
Render exact user text as a subtitle PNG. Centered, 2–3 lines. Hebrew/RTL and any language safe.
"""
from pathlib import Path


def render_subtitle_png(text: str, output_path: Path, duration_sec: float = 4.0) -> None:
    """
    Render text as semi-transparent PNG for overlay. Centered; long text wraps to 2–3 lines.
    Video size 1280x720; subtitle area at bottom. Safe for RTL/Hebrew.
    """
    from PIL import Image, ImageDraw, ImageFont

    w, h = 1280, 720
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_size = 48
    font = None
    for name in ["Arial", "arial", "David", "Tahoma", "DejaVuSans", "FreeSans", "LiberationSans-Regular"]:
        try:
            font = ImageFont.truetype(name, font_size)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    # Wrap to 2 lines (or 3 if long). ~40 chars per line for 100 char max
    lines = _wrap_text(text, max_chars=40, max_lines=3)
    if not lines:
        lines = [text[:40]]

    y_start = h - 180
    line_height = 52
    for i, line in enumerate(lines):
        y = y_start + i * line_height
        # Get line width to center (PIL ImageDraw.textbbox in Pillow 9+)
        try:
            bbox = draw.textbbox((0, 0), line, font=font)
            line_w = bbox[2] - bbox[0]
        except AttributeError:
            line_w = len(line) * (font_size // 2)  # rough fallback
        x = max(0, (w - line_w) // 2)
        # Shadow then text (centered)
        draw.text((x + 2, y + 2), line, font=font, fill=(0, 0, 0, 220))
        draw.text((x, y), line, font=font, fill=(255, 255, 255, 250))

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(output_path), "PNG")


def _wrap_text(text: str, max_chars: int, max_lines: int = 3) -> list[str]:
    """Split into lines (max_lines); works for Hebrew and LTR."""
    text = text.strip()
    if not text:
        return []
    lines = []
    words = text.split()
    current = []
    for word in words:
        trial = " ".join(current + [word]) if current else word
        if len(trial) <= max_chars:
            current.append(word)
        else:
            if current:
                lines.append(" ".join(current))
                if len(lines) >= max_lines:
                    break
            current = [word] if len(word) <= max_chars else [word[:max_chars]]
    if current and len(lines) < max_lines:
        lines.append(" ".join(current))
    return lines[:max_lines]
