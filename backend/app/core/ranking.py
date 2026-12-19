"""Pairwise logistic ranking with a separate model per project and feature set."""

from collections import defaultdict
from functools import lru_cache

import numpy as np
from sqlalchemy import select

from app.models import Insight, Vote


def signature(item):
    return tuple(k for k in ("eff", "clip", "dino") if k in item.signals["providers"])


def features(photo, item):
    s = item.signals
    base = photo.quality
    scores = []
    if "nima" in s:
        scores.append((s["nima"] - 1) * 100 / 9)
    if "musiq" in s:
        scores.append(s["musiq"])
    if scores:
        base = 0.6 * base + 0.4 * float(np.clip(np.mean(scores), 0, 100))
    if s.get("closed"):
        base -= 6
    values = [
        photo.sharpness / 100,
        photo.exposure / 100,
        photo.contrast / 100,
        s.get("smile", 0),
        s.get("jaw_open", 0),
        float(bool(s.get("closed"))),
        base / 100,
    ]
    emb = np.frombuffer(item.vector or b"", dtype=np.float32)
    return base, np.concatenate([np.array(values, dtype=np.float32), emb])


def fit(x, pairs):
    # Each directed difference is winner minus alternative.
    if not pairs:
        return np.zeros(len(x), dtype=np.float32)
    diffs = np.stack([x[a] - x[b] for a, b in pairs])
    weights = np.zeros(x.shape[1], dtype=np.float32)
    for _ in range(40):
        grad = (
            (1 / (1 + np.exp(np.clip(diffs @ weights, -30, 30)))) @ diffs / len(pairs)
        )
        weights += 0.35 * (grad - 0.15 * weights)
    return 18 * np.tanh(x @ weights)


def update_scores(db, pid, photos):
    by_id = {p.id: p for p in photos}
    buckets = defaultdict(list)
    votes = list(db.scalars(select(Vote).filter_by(project_id=pid)))
    for row in db.scalars(select(Insight).filter_by(project_id=pid)):
        if row.photo_id in by_id:
            buckets[signature(row)].append(row)
    for items in buckets.values():
        index = {s.photo_id: i for i, s in enumerate(items)}
        pairs = [
            (index[v.winner], index[v.low + v.high - v.winner])
            for v in votes
            if v.low in index and v.high in index
        ]
        base, x = zip(*(features(by_id[i.photo_id], i) for i in items))
        x = np.stack(x)
        adjustment = fit(x - x.mean(axis=0), pairs)
        for item, score in zip(items, np.array(base) + adjustment):
            item.score = round(float(np.clip(score, 0, 100)), 2)
            by_id[item.photo_id].review_score = item.score


@lru_cache(maxsize=1)
def search_index(vectors):
    # Keep one immutable index, invalidated by changes in the ordered vector set.
    x = np.stack([np.frombuffer(v, dtype=np.float32) for v in vectors])
    try:
        import faiss

        if len(x) >= 2000:
            index = faiss.IndexHNSWFlat(x.shape[1], 32, faiss.METRIC_INNER_PRODUCT)
            index.hnsw.efSearch = 80
            engine = "FAISS HNSW"
        else:
            index = faiss.IndexFlatIP(x.shape[1])
            engine = "FAISS flat"
        index.add(x)
        return engine, index
    except (ImportError, RuntimeError, OSError):
        return "NumPy", x


def neighbors(rows, photo_id, k=24):
    seed = next((r for r in rows if r.photo_id == photo_id and r.vector), None)
    if seed is None:
        return None
    items = [r for r in rows if r.vector and signature(r) == signature(seed)]
    engine, index = search_index(tuple(r.vector for r in items))
    q = np.frombuffer(seed.vector, dtype=np.float32).reshape(1, -1)
    limit = min(k + 1, len(items))
    if engine == "NumPy":
        scores = index @ q[0]
        result = ((i, scores[i]) for i in np.argsort(-scores)[:limit])
    else:
        scores, ids = index.search(q, limit)
        result = zip(ids[0], scores[0])
    return {
        "engine": engine,
        "matches": [
            {"id": items[i].photo_id, "cosine": round(float(np.clip(v, -1, 1)), 4)}
            for i, v in result
            if i >= 0 and items[i].photo_id != photo_id
        ][:k],
    }
