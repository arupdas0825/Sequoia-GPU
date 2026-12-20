from PIL import Image
from app.core.duplicate_analysis import fingerprints
from app.core.processing import decode


def test_ingest_normalizes_grayscale_and_rgba(tmp_path):
    image = Image.new("L", (40, 50), 107)
    expected = fingerprints(image.convert("RGB"))
    for mode in ("L", "RGBA"):
        path = tmp_path / f"{mode}.png"
        image.convert(mode).save(path)
        assert fingerprints(decode(path)[0]) == expected
