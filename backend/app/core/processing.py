import hashlib
import warnings

import cv2
import numpy as np
import rawpy
from PIL import Image, ImageOps

from app.config import MAX_PIXELS, RASTER, RAW
from app.core.duplicate_analysis import fingerprints
from app.core.gpu_telemetry import accelerator

# This trained frontal-face detector ships locally with OpenCV. It is only
# called from the single decoder worker, and never produces identity data.
cv2.setNumThreads(1)
detector = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)


def face_count(gray):
    height, width = gray.shape
    scale = min(1.0, 640 / max(width, height))
    if detector.empty() or min(width, height) * scale < 24:
        return None
    sample = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return len(
        detector.detectMultiScale(
            cv2.equalizeHist(sample), scaleFactor=1.15, minNeighbors=5, minSize=(24, 24)
        )
    )


def decode(path):
    ext = path.suffix[1:]
    if ext in RAW:
        with rawpy.imread(str(path)) as raw:
            width, height = raw.sizes.width, raw.sizes.height
            if width * height > MAX_PIXELS:
                raise ValueError("Image exceeds 110 megapixels")
            image = Image.fromarray(
                raw.postprocess(half_size=True, use_camera_wb=True, output_bps=8)
            )
            if raw.sizes.flip in (5, 6):
                width, height = height, width
    else:
        with (
            warnings.catch_warnings(),
            Image.open(path, formats=[RASTER[ext]]) as original,
        ):
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            if original.width * original.height > MAX_PIXELS:
                raise ValueError("Image exceeds 110 megapixels")
            width, height = original.size
            if original.getexif().get(274) in (5, 6, 7, 8):
                width, height = height, width
            original.draft("RGB", (1536, 1536))
            original.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
            original.load()
            image = ImageOps.exif_transpose(original).convert("RGB")
    image.thumbnail((1536, 1536), Image.Resampling.LANCZOS)
    return image, width, height


def metadata(path):
    try:
        with Image.open(path) as im:
            exif = im.getexif()
            model = exif.get(272)
            date = exif.get_ifd(34665).get(36867) or exif.get(36867) or exif.get(306)
            return str(model).strip() if model else None, str(
                date
            ).strip() if date else None
    except Exception:
        return None, None


def prepare(path):
    image, w, h = decode(path)
    model, date = metadata(path)
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    image.save(path.with_suffix(".preview.jpg"), quality=91)
    image.thumbnail((420, 420), Image.Resampling.LANCZOS)
    image.save(path.with_suffix(".thumb.jpg"), quality=85)
    return dict(
        width=w, height=h, camera_model=model, exif_datetime=date, sha256=digest
    )


def analyze(path):
    image, _, _ = decode(path)
    (gray, lap, hist), device = accelerator.calculate(np.ascontiguousarray(image))
    interior = lap[1:-1, 1:-1]
    variance = float(interior.var()) if interior.size else 0
    mean = float(hist @ np.arange(256)) / gray.size
    clipped = float(hist[:4].sum() + hist[-4:].sum()) / gray.size
    sharpness = round(100 * variance / (variance + 180), 1)
    exposure = round(100 * (1 - abs(mean - 127.5) / 127.5) * (1 - clipped), 1)
    contrast = round(min(100, float(gray.std()) * 2), 1)
    quality = round(0.55 * sharpness + 0.30 * exposure + 0.15 * contrast, 1)
    return dict(
        sharpness=sharpness,
        exposure=exposure,
        contrast=contrast,
        quality=quality,
        face_count=face_count(gray),
        blurry=variance < 120,
        device=device,
        **fingerprints(image),
    )
