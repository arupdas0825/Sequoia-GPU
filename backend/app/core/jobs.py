"""A single decoder queue limits peak RAM. Run one API worker per data directory."""

import logging
from concurrent.futures import CancelledError, ThreadPoolExecutor
from threading import Event, RLock
from time import monotonic

from fastapi import HTTPException
from sqlalchemy import delete, select

from app.core import ranking, vision
from app.core.duplicate_analysis import match_groups, rank
from app.core.processing import analyze
from app.models import Group, Insight, Job, Photo, SessionLocal

pool = ThreadPoolExecutor(max_workers=1)
# Mutators and scheduling take the same lock. The worker never takes it,
# so deletion can signal and join a job before removing any files.
mutation = RLock()
running = {}


def busy(pid):
    entry = running.get(pid)
    return bool(entry and not entry[1].done())


def require_idle(pid):
    if busy(pid):
        raise HTTPException(409, "Wait for analysis or cancel it first.")


def schedule(pid, folder):
    require_idle(pid)
    with SessionLocal.begin() as db:
        ids = list(
            db.scalars(
                select(Photo.id)
                .filter_by(project_id=pid, trashed=False)
                .order_by(Photo.id)
            )
        )
        if not ids:
            raise HTTPException(400, "Import photos before starting analysis.")
        job = Job(project_id=pid, total=len(ids), stage="Queued")
        db.add(job)
        db.flush()
    cancel = Event()
    running[pid] = (cancel, pool.submit(run, pid, job.id, folder, ids, cancel))
    return job


def stop(pid):
    if pid in running:
        cancel, future = running[pid]
        cancel.set()
        if future.cancel():
            with SessionLocal.begin() as db:
                job = db.scalar(select(Job).filter_by(project_id=pid, status="running"))
                if job:
                    job.status = "cancelled"
                    job.stage = "Cancelled"
        else:
            future.result()
        del running[pid]


def stop_all():
    with mutation:
        for pid in list(running):
            stop(pid)


def regroup(db, pid, check=lambda: None):
    photos = list(
        db.scalars(
            select(Photo)
            .filter_by(project_id=pid, trashed=False, status="analyzed")
            .order_by(Photo.id)
        )
    )
    ranking.update_scores(db, pid, photos)
    groups = []
    for category, bucket, score in match_groups(photos, check):
        best = max(
            bucket,
            key=rank
            if category == "exact"
            else lambda p: (getattr(p, "review_score", p.quality), rank(p)),
        )
        reason = (
            "Identical SHA-256. First imported copy suggested."
            if category == "exact"
            else f"Highest review score ({best.review_score}/100), including enabled signals and any applicable preferences."
            if hasattr(best, "review_score")
            else f"Highest quality estimate ({best.quality}/100). Ties favor resolution, then import order."
        )
        groups.append(
            Group(
                project_id=pid,
                category=category,
                members=[p.id for p in bucket],
                recommended=best.id,
                similarity=score,
                rationale=reason,
            )
        )
    check()
    db.execute(delete(Group).filter_by(project_id=pid))
    db.add_all(groups)


def run(pid, jid, folder, ids, cancel):
    def check():
        if cancel.is_set():
            raise CancelledError()

    try:
        with SessionLocal() as db:
            job = db.get(Job, jid)
            check()
            db.execute(delete(Group).filter_by(project_id=pid))
            started = monotonic()
            missed = 0
            job.stage = "Measuring image quality"
            db.commit()
            for photo_id in ids:
                check()
                photo = db.get(Photo, photo_id)
                old = db.get(Insight, photo_id)
                if old:
                    db.delete(old)
                try:
                    path = folder / photo.storage
                    if (
                        path.parent != folder
                        or path.is_symlink()
                        or folder.is_symlink()
                    ):
                        raise ValueError("Unsafe local copy")
                    result = analyze(path)
                except Exception:
                    logging.exception("Cannot analyze photo %s", photo_id)
                    photo.status = "failed"
                    photo.error = (
                        "Could not decode local copy. Check storage or import again."
                    )
                    job.failed += 1
                else:
                    for key, value in result.items():
                        setattr(photo, key, value)
                    info = {"providers": {}, "failed": []}
                    vector = None
                    if vision.ENABLED:
                        try:
                            info, vector = vision.infer(path)
                        except Exception:
                            logging.exception("AI preview failed")
                            info["failed"] = vision.ENABLED
                    missed += int(bool(info["failed"]))
                    db.merge(
                        Insight(
                            photo_id=photo_id,
                            project_id=pid,
                            signals=info,
                            vector=vector,
                        )
                    )
                    photo.status = "analyzed"
                    photo.error = None
                    job.cuda += int(photo.device == "CUDA")
                job.done += 1
                if vision.ENABLED or job.total <= 20 or job.done % 8 == 0:
                    db.commit()
            job.stage = "Comparing frames"
            db.commit()
            regroup(db, pid, check)
            job.stage = "Finalizing review"
            db.commit()
            vision.track(
                dict(
                    photos=job.total,
                    failures=job.failed,
                    ai_incomplete=missed,
                    cuda_frames=job.cuda,
                    seconds=monotonic() - started,
                )
            )
            check()
            job.status = "completed" if not job.failed else "partial"
            job.stage = "Review ready" if not job.failed else "Some files failed"
            db.commit()
    except Exception as exc:
        cancelled = isinstance(exc, CancelledError)
        if not cancelled:
            logging.exception("Analysis failed")
        with SessionLocal.begin() as db:
            job = db.get(Job, jid)
            job.status = "cancelled" if cancelled else "failed"
            job.stage = "Cancelled" if cancelled else "Analysis failed"
            job.error = (
                None if cancelled else "Check local files and storage, then retry."
            )
