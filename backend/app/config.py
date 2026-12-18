import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("SEQUOIA_DATA", ROOT / ".sequoia")).resolve()
RAW = {"dng", "cr2", "cr3", "arw", "nef"}
RASTER = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "webp": "WEBP",
    "tif": "TIFF",
    "tiff": "TIFF",
}
MAX_FILE_BYTES = 256 * 1024**2
MAX_PIXELS = 110_000_000
