from PIL import Image
from app.core.duplicate_analysis import fingerprints


def test_grayscale_and_rgba_have_consistent_rgb_features():
    image = Image.new("L", (40, 50), 107)
    expected = fingerprints(image.convert("RGB"))
    assert expected["color"] == [107] * 3
    for mode in ("L", "RGBA"):
        assert fingerprints(image.convert(mode)) == expected
