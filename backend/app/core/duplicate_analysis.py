"""Multiple independent match types can share a representative photo."""

from collections import defaultdict
from datetime import datetime

import numpy as np
from PIL import Image

# First eight frequencies of the 32 point DCT-II.
DCT = np.cos(np.pi / 32 * np.outer(np.arange(8), np.arange(32) + 0.5))
BIT_COUNTS = np.array([i.bit_count() for i in range(256)], dtype=np.uint8)


def fingerprints(image):
    image = image.convert("RGB")
    gray = image.convert("L")
    small = np.asarray(gray.resize((32, 32), Image.Resampling.LANCZOS), dtype=float)
    coeff = np.round(DCT @ small @ DCT.T, 5).ravel()
    coeff[0] = 0
    gradient = np.asarray(gray.resize((9, 8), Image.Resampling.LANCZOS))
    return dict(
        phash=np.packbits(coeff > np.median(coeff[1:])).tobytes().hex(),
        dhash=np.packbits(gradient[:, 1:] > gradient[:, :-1]).tobytes().hex(),
        color=list(image.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))),
    )


def rank(p):
    return (p.quality, p.width * p.height, -p.id)


def match_groups(photos, check):
    by_hash = defaultdict(list)
    for p in photos:
        by_hash[p.sha256].append(p)
    reps = []
    for bucket in by_hash.values():
        bucket.sort(key=rank, reverse=True)
        reps.append(bucket[0])
        if len(bucket) > 1:
            yield "exact", bucket, 100.0
    # Compare anchors to remaining images in linear memory. Avoid transitive chains.
    reps.sort(key=rank, reverse=True)
    if len(reps) < 2:
        return
    colors = np.array([p.color for p in reps], dtype=np.int16)
    features = np.array(
        [list(bytes.fromhex(p.phash + p.dhash)) for p in reps], dtype=np.uint8
    )
    for category, limit, color_limit in [("near", 16, 28), ("visual", 34, 55)]:
        available = np.ones(len(reps), dtype=bool)
        for i, p in enumerate(reps):
            check()
            if not available[i]:
                continue
            available[i] = False
            ids = np.flatnonzero(available)
            dist = BIT_COUNTS[features[ids] ^ features[i]].sum(axis=1)
            color = np.abs(colors[ids] - colors[i]).max(axis=1)
            match = (color <= color_limit) & (dist <= limit)
            if category == "visual":
                match &= (dist > 16) | (color > 28)
            selected = ids[match]
            if selected.size:
                available[selected] = False
                score = round(100 * (1 - float(dist[match].mean()) / 128), 1)
                yield category, [p] + [reps[j] for j in selected], score
    cameras = defaultdict(list)
    for p in reps:
        if p.exif_datetime and p.camera_model:
            try:
                dt = datetime.strptime(p.exif_datetime, "%Y:%m:%d %H:%M:%S")
            except ValueError:
                continue
            cameras[p.camera_model].append((dt, p))
    for frames in cameras.values():
        frames.sort(key=lambda pair: pair[0])
        group = []
        start = frames[0][0]
        for dt, p in frames:
            if group and (dt - start).total_seconds() > 3:
                if len(group) > 1:
                    yield "burst", group, None
                group = []
            if not group:
                start = dt
            group.append(p)
        if len(group) > 1:
            yield "burst", group, None
