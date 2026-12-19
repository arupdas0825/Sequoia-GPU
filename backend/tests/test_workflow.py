import io
import json
import os
import threading
import time
import uuid
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from sqlalchemy import select

from app.core import gpu_telemetry, jobs
from app.main import app
from app.models import Batch, Group, Job, Photo, SessionLocal


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def create(c, name="Spring"):
    response = c.post("/api/projects", json={"name": name})
    assert response.status_code == 201, response.text
    return "/api/projects/" + str(response.json()["id"])


def picture(fmt="PNG", scale=1, offset=0):
    img = Image.new("RGB", (320 * scale, 180 * scale), "ivory")
    ImageDraw.Draw(img).ellipse(
        ((35 + offset) * scale, 12 * scale, 130 * scale, 144 * scale), fill="#415f45"
    )
    buf = io.BytesIO()
    exif = Image.Exif()
    exif[272] = "Test camera"
    exif[306] = "2026:03:10 11:12:00"
    img.save(buf, fmt, exif=exif)
    return buf.getvalue()


def upload(c, p, files, key=None):
    r = c.post(
        p + "/upload",
        files=[("files", (name.split("/")[-1], data)) for name, data in files],
        data={
            "info": json.dumps(
                {"key": key or str(uuid.uuid4()), "paths": [name for name, _ in files]}
            )
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def process(c, p):
    r = c.post(p + "/process")
    assert r.status_code == 200, r.text
    for _ in range(500):
        job = c.get(p + "/status").json()
        if job["status"] != "running":
            return job
        time.sleep(0.02)
    pytest.fail("Analysis did not finish")


def test_review(client):
    c = client
    p = create(c, "আলো")
    key = str(uuid.uuid4())
    batch = [
        ("one/a.png", picture()),
        ("two/a.png", picture()),
        ("resized.png", picture(scale=2)),
        ("bad.jpg", b"no"),
        ("../outside.png", picture()),
        ("wrong.jpg", picture()),
    ]
    for _ in range(2):
        result = upload(c, p, batch, key)
        assert result["accepted"] == 3 and len(result["rejected"]) == 3
    job = process(c, p)
    assert job["status"] == "completed" and job["done"] == 3
    data = c.get(p).json()
    photos = data["photos"]
    assert len(photos) == 3
    assert {g["category"] for g in data["groups"]} == {"exact", "near", "burst"}
    ids = [ph["id"] for ph in photos]
    assert c.get(p + f"/photos/{ids[0]}").headers["content-type"] == "image/jpeg"
    assert c.post(
        p + "/selection", json={"photo_ids": ids[:1], "action": "keep"}
    ).is_success
    z = zipfile.ZipFile(io.BytesIO(c.get(p + "/export").content))
    assert z.read(z.namelist()[0]) == batch[0][1]
    payload = {"photo_ids": ids[:2], "action": "trash"}
    assert c.post(p + "/selection", json=payload).status_code == 400
    assert (
        c.post(p + "/selection?confirm=true", json=payload).json()["freed_bytes"] == 0
    )
    assert not c.get(p).json()["groups"]
    assert c.post(p + "/selection", json={**payload, "action": "restore"}).is_success
    assert len(c.get(p).json()["groups"]) == 3
    assert c.get(p).json()["photos"][0]["kept"]


def test_isolation(client, monkeypatch):
    c = client
    a, b = create(c), create(c)
    for p in (a, b):
        upload(c, p, [("a.png", picture())])
    bid = c.get(b).json()["photos"][0]["id"]
    assert c.get(a + f"/photos/{bid}").status_code == 404
    assert (
        c.post(
            a + "/selection?confirm=true", json={"photo_ids": [bid], "action": "trash"}
        ).status_code
        == 409
    )
    assert c.delete(a).status_code == 400
    assert (
        c.delete(
            a + "?confirm=true", headers={"Origin": "https://example.org"}
        ).status_code
        == 403
    )
    with monkeypatch.context() as patch:

        def fail(path):
            raise PermissionError()

        patch.setattr("app.api.routes.shutil.rmtree", fail)
        assert c.delete(a + "?confirm=true").status_code == 409
        assert c.get(a).status_code == 409
    assert c.delete(a + "?confirm=true").is_success
    assert c.get(a).status_code == 404
    assert c.get(b + f"/photos/{bid}").is_success
    with SessionLocal() as db:
        for model in (Photo, Batch, Job, Group):
            assert not db.scalar(
                select(model).filter_by(project_id=int(a.split("/")[-1]))
            )
    assert create(c) != a


def test_cancel_and_delete(client, monkeypatch):
    p = create(client)
    upload(client, p, [("a.jpg", picture("JPEG"))] * 4)
    entered = threading.Event()
    original = jobs.analyze

    def slow(path):
        entered.set()
        time.sleep(0.2)
        return original(path)

    monkeypatch.setattr(jobs, "analyze", slow)
    assert client.post(p + "/process").is_success
    assert entered.wait(3)
    assert client.post(p + "/process").status_code == 409
    assert client.post(p + "/cancel").json()["status"] == "cancelled"
    assert client.post(p + "/process").is_success
    assert client.delete(p + "?confirm=true").is_success


def test_formats(client):
    p = create(client)
    batch = [
        ("a." + ext, picture(fmt))
        for ext, fmt in [
            ("jpeg", "JPEG"),
            ("tif", "TIFF"),
            ("webp", "WEBP"),
            ("png", "PNG"),
        ]
    ]
    assert upload(client, p, batch)["accepted"] == 4
    assert process(client, p)["done"] == 4
    assert client.get("/api/projects").json()[0]["processed_count"] == 4


def test_fallback(client, monkeypatch):
    monkeypatch.setattr(gpu_telemetry.accelerator, "library", None)
    outcome = client.post("/api/system/benchmark").json()
    assert outcome["cpu_ms"] > 0 and outcome["cuda_ms"] is None
    assert outcome["system"]["used"] is None


def test_raw_samples(client):
    directory = os.getenv("RAW_SAMPLES")
    if not directory:
        pytest.skip("Set RAW_SAMPLES to exercise real camera files")
    p = create(client)
    batch = [
        (f.name, f.read_bytes())
        for f in Path(directory).iterdir()
        if f.suffix in (".arw", ".cr3", ".cr2", ".nef", ".dng")
    ]
    assert len(batch) >= 5
    assert upload(client, p, batch)["accepted"] == len(batch)
    assert process(client, p)["status"] == "completed"


def test_visual_category_and_unrelated_solids(client):
    p = create(client)
    batch = []
    for idx, color in enumerate(["#000000", "#282828", "#ffffff"]):
        buf = io.BytesIO()
        Image.new("RGB", (60, 60), color).save(buf, "PNG")
        batch.append((f"{idx}.png", buf.getvalue()))
    upload(client, p, batch)
    assert process(client, p)["status"] == "completed"
    groups = client.get(p).json()["groups"]
    assert len(groups) == 1 and groups[0]["category"] == "visual"
    assert len(groups[0]["members"]) == 2


def test_partial_failure_and_retry(client, monkeypatch):
    p = create(client)
    upload(client, p, [("a.png", picture()), ("b.png", picture(scale=2))])
    original = jobs.analyze

    def fail_once(path):
        monkeypatch.setattr(jobs, "analyze", original)
        raise OSError()

    monkeypatch.setattr(jobs, "analyze", fail_once)
    job = process(client, p)
    assert job["failed"] == 1 and job["status"] == "partial"
    assert process(client, p)["status"] == "completed"
    assert all(ph["face_count"] is not None for ph in client.get(p).json()["photos"])


def test_queued_cancellation(client):
    p = create(client)
    upload(client, p, [("x.png", picture())])
    pause = threading.Event()
    blocking = jobs.pool.submit(pause.wait, 5)
    try:
        assert client.post(p + "/process").is_success
        assert client.post(p + "/cancel").json()["status"] == "cancelled"
    finally:
        pause.set()
        blocking.result()


def test_ingest_rolls_back_files_on_database_failure(client, monkeypatch):
    from sqlalchemy.exc import OperationalError

    from app.config import DATA
    from app.models import Project

    c = client
    p = create(c)
    with SessionLocal() as db:
        directory = DATA / db.get(Project, int(p.split("/")[-1])).storage

    def fail(*args, **kwargs):
        if not args[0].new:
            return
        raise OperationalError("transaction", {}, OSError())

    with monkeypatch.context() as patch:
        patch.setattr(SessionLocal.class_, "flush", fail)
        response = c.post(
            p + "/upload",
            files={"files": ("test.png", picture())},
            data={
                "info": json.dumps({"key": str(uuid.uuid4()), "paths": ["test.png"]})
            },
        )
        assert response.status_code == 500
    assert directory.exists() and not list(directory.iterdir())
    assert c.get(p).json()["photos"] == []


def test_preferences_and_search(client, monkeypatch):
    import numpy as np

    from app.core import vision

    p = create(client)
    upload(client, p, [("a.png", picture()), ("b.png", picture(scale=2))])
    monkeypatch.setattr(vision, "ENABLED", ["eff", "face"])
    vectors = iter([[1, 0], [0, 1]])

    def infer(path):
        return {"providers": {"eff": "test"}, "failed": ["face"]}, np.array(
            next(vectors), dtype=np.float32
        ).tobytes()

    monkeypatch.setattr(vision, "infer", infer)
    assert process(client, p)["status"] == "completed"
    data = client.get(p).json()
    assert data["ai_models"] == ["eff", "face"]
    a, b = data["photos"]
    assert a["ai"]["failed"] == ["face"] and "vector" not in a["ai"]
    search = client.get(p + "/similar/" + str(a["id"])).json()
    assert search["matches"] == [{"id": b["id"], "cosine": 0.0}]
    endpoint = p + "/preferences"
    for win, other in [(a, b), (b, a)]:
        assert client.post(
            endpoint, params={"winner": win["id"], "other": other["id"]}
        ).is_success
        updated = client.get(p).json()
        assert updated["votes"] == 1
        assert all(g["recommended"] == win["id"] for g in updated["groups"])
        assert not any(photo["kept"] for photo in updated["photos"])
    assert (
        client.post(endpoint, params={"winner": a["id"], "other": a["id"]}).status_code
        == 409
    )
    assert client.delete(endpoint).is_success
    assert client.get(p).json()["votes"] == 0
    monkeypatch.setattr(vision, "ENABLED", [])
    assert process(client, p)["status"] == "completed"
    assert client.get(p + "/similar/" + str(a["id"])).status_code == 404
    assert client.delete(p + "?confirm=true").is_success


def test_face_signals_and_quality():
    from types import SimpleNamespace as NS

    from app.core import ranking, vision

    def face(left, right):
        attrs = dict(
            eyeBlinkLeft=left,
            eyeBlinkRight=right,
            mouthSmileLeft=0.8,
            mouthSmileRight=0.6,
            jawOpen=0.3,
        )
        return [NS(category_name=k, score=v) for k, v in attrs.items()]

    signals = vision.expressions([face(0.8, 0.7), face(0.8, 0.2)])
    assert signals == dict(faces=2, closed=1, smile=0.7, jaw_open=0.3)
    signals.update(nima=5.5, musiq=50)
    score, _ = ranking.features(
        NS(quality=50, sharpness=50, exposure=50, contrast=50),
        NS(signals=signals, vector=None),
    )
    assert score == 44
