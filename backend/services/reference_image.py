"""Resize and save uploaded image to match Sora size (1280x720) for input_reference."""
from pathlib import Path


def save_reference_image(
    image_data: bytes,
    output_path: Path,
    target_size: tuple[int, int] = (1280, 720),
) -> Path:
    """
    Save image and resize to target_size (Sora requires matching resolution).
    Crops center to fill; saves as PNG.
    """
    from PIL import Image
    import io

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(io.BytesIO(image_data))
    img = img.convert("RGB")
    w, h = target_size
    # Resize so the image covers the target, then crop center
    try:
        resample = Image.Resampling.LANCZOS
    except AttributeError:
        resample = Image.LANCZOS
    img.thumbnail((w * 2, h * 2), resample)
    iw, ih = img.size
    if iw < w or ih < h:
        scale = max(w / iw, h / ih)
        img = img.resize((int(iw * scale), int(ih * scale)), resample)
        iw, ih = img.size
    # Crop center to exact size
    left = (iw - w) // 2
    top = (ih - h) // 2
    img = img.crop((left, top, left + w, top + h))
    img.save(str(output_path), "PNG")
    return output_path
