"""CPU near-duplicate benchmark on built-in scikit-image examples."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
from time import perf_counter
from types import SimpleNamespace

from PIL import Image
from skimage import data
from app.core.duplicate_analysis import fingerprints, match_groups

photos = []
start = perf_counter()
for label in ("astronaut", "camera", "coffee", "chelsea", "rocket", "coins", "moon", "page"):
    image = Image.fromarray(getattr(data, label)()).convert("RGB")
    buf = BytesIO()
    image.save(buf, "JPEG", quality=65)
    buf.seek(0)
    for variant in (image, Image.open(buf), image.resize((180, 180))):
        photos.append(SimpleNamespace(
            id=len(photos), label=label, quality=1, width=variant.width, height=variant.height,
            sha256=sha256(variant.tobytes()).hexdigest(), exif_datetime=None, camera_model=None,
            **fingerprints(variant)))
elapsed = perf_counter() - start
expected = {(a.id,b.id) for a,b in combinations(photos, 2) if a.label == b.label}
predicted = set()
start = perf_counter()
for kind, group, _ in match_groups(photos, lambda: None):
    if kind in ("exact", "near", "visual"):
        predicted.update(combinations(sorted(p.id for p in group), 2))
true = len(expected & predicted)
print(dict(images=len(photos), positive_pairs=len(expected), predicted_pairs=len(predicted),
           true_positives=true, precision=true/max(len(predicted),1), recall=true/len(expected),
           prepare_seconds=elapsed, match_seconds=perf_counter()-start))
