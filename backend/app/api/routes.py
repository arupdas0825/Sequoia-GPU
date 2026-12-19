import logging
import re
import shutil
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import ValidationError
from sqlalchemy import delete, func, select
from sqlalchemy.orm import defer
from zipstream import ZipStream

from app.config import DATA, MAX_FILE_BYTES, RASTER, RAW
from app.core import jobs, ranking, vision
from app.core.gpu_telemetry import benchmark, get_gpu_telemetry
from app.core.processing import prepare
from app.models import Batch, Group, Insight, Job, Photo, Project, SessionLocal, Vote
from app.schemas import BatchInfo, CreateProject, Selection

router = APIRouter(prefix="/api")
router.get("/system/gpu")(get_gpu_telemetry)
router.post("/system/benchmark")(benchmark)


def project(db, pid, *, deleting=False):
    p = db.get(Project, pid)
    if not p:
        raise HTTPException(404, "Project not found.")
    if p.deleting and not deleting:
        raise HTTPException(
            409, "Cleanup incomplete. Retry Delete Project from Projects."
        )
    return p


def folder(p):
    if not re.fullmatch("[a-f0-9]{32}", p.storage):
        raise HTTPException(409, "Unsafe project directory.")
    directory = DATA / p.storage
    if directory.is_symlink() or directory.resolve().parent != DATA:
        raise HTTPException(409, "Project directory must be inside local storage.")
    return directory


def file_path(p, photo):
    directory = folder(p)
    path = directory / photo.storage
    if path.parent != directory or path.is_symlink() or not path.is_file():
        raise HTTPException(409, "Local copy missing or inaccessible.")
    return path


def summary(p, count=0, processed=0, cover=None):
    return dict(
        id=p.id,
        name=p.name,
        event_date=p.event_date,
        created_at=p.created_at,
        status="Cleanup failed"
        if p.deleting
        else "Processing"
        if jobs.busy(p.id)
        else "Ready",
        photo_count=count,
        processed_count=processed,
        cover=None if p.deleting else cover,
    )


@router.get("/projects")
def projects():
    with SessionLocal() as db:
        stats = {
            pid: (count, done, cover)
            for pid, count, done, cover in db.execute(
                select(
                    Photo.project_id,
                    func.count(),
                    func.count().filter(Photo.status == "analyzed"),
                    func.min(Photo.id),
                )
                .filter_by(trashed=False)
                .group_by(Photo.project_id)
            )
        }
        return [
            summary(p, *stats.get(p.id, ()))
            for p in db.scalars(select(Project).order_by(Project.id.desc()))
        ]


@router.post("/projects", status_code=201)
def create_project(payload: CreateProject):
    p = Project(
        name=payload.name,
        event_date=payload.event_date and payload.event_date.isoformat(),
        storage=uuid4().hex,
    )
    with jobs.mutation, SessionLocal.begin() as db:
        db.add(p)
        db.flush()
        return summary(p)


@router.delete("/projects/{pid}")
def delete_project(pid: int, confirm: bool = False):
    if not confirm:
        raise HTTPException(400, "Confirm project deletion first.")
    with jobs.mutation, SessionLocal() as db:
        p = project(db, pid, deleting=True)
        jobs.stop(pid)
        target = folder(p)
        p.deleting = True
        db.commit()
        try:
            try:
                target.lstat()
            except FileNotFoundError:
                pass
            else:
                shutil.rmtree(target)
            try:
                target.lstat()
            except FileNotFoundError:
                pass
            else:
                raise OSError("Incomplete cleanup")
        except OSError as exc:
            raise HTTPException(
                409,
                "Cleanup incomplete. Check file permissions and retry Delete Project.",
            ) from exc
        db.delete(p)
        db.commit()
        ranking.search_index.cache_clear()
        return {"deleted": pid}


def import_one(p, upload, relative):
    parts = relative.split("/")
    name = parts[-1]
    if (
        len(relative) > 4096
        or any(part in ("", ".", "..") for part in parts)
        or re.search(r"[\\:\x00-\x1f]", relative)
        or name != upload.filename
    ):
        raise ValueError("Invalid relative path")
    ext = Path(name).suffix[1:].lower()
    if ext not in RAW and ext not in RASTER:
        raise ValueError("Unsupported format")
    if not upload.size or upload.size > MAX_FILE_BYTES:
        raise ValueError("File empty or larger than 256 MiB")
    directory = folder(p)
    directory.mkdir(exist_ok=True)
    path = directory / (uuid4().hex + "." + ext)
    try:
        with path.open("xb") as out:
            shutil.copyfileobj(upload.file, out, 1024 * 1024)
        try:
            info = prepare(path)
        except Exception as exc:
            logging.info("Decode or preview failed", exc_info=True)
            raise ValueError(
                "Unreadable image, unsupported camera, or preview could not be saved"
            ) from exc
        return Photo(
            project_id=p.id,
            filename=name,
            relative_path=relative,
            storage=path.name,
            file_size=upload.size,
            **info,
        )
    except Exception:
        for file in directory.glob(path.stem + ".*"):
            file.unlink()
        raise


@contextmanager
def upload_transaction():
    # Keep files only after the corresponding SQLite transaction commits.
    created = []
    try:
        with SessionLocal.begin() as db:
            yield db, created
    except Exception:
        for path in created:
            for suffix in (path.suffix, ".preview.jpg", ".thumb.jpg"):
                path.with_suffix(suffix).unlink(missing_ok=True)
        raise


@router.post("/projects/{pid}/upload")
def upload(pid: int, files: list[UploadFile], info: str = Form()):
    try:
        batch = BatchInfo.model_validate_json(info)
    except ValidationError as exc:
        raise HTTPException(422, "Invalid upload information.") from exc
    if len(files) != len(batch.paths):
        raise HTTPException(422, "One path is required per photo.")
    with jobs.mutation, upload_transaction() as (db, created):
        p = project(db, pid)
        key = f"{pid}-{batch.key}"
        previous = db.get(Batch, key)
        if previous:
            return previous.result
        jobs.require_idle(pid)
        rejected = []
        for f, path in zip(files, batch.paths):
            try:
                ph = import_one(p, f, path)
                created.append(folder(p) / ph.storage)
                db.add(ph)
            except ValueError as exc:
                rejected.append({"path": path, "reason": str(exc)})
            except OSError:
                rejected.append(
                    {
                        "path": path,
                        "reason": "Cannot store copy. Check free space and permissions.",
                    }
                )
        result = dict(accepted=len(files) - len(rejected), rejected=rejected)
        db.add(Batch(project_id=pid, key=key, result=result))
        return result


def photo_info(photo):
    return {
        column.name: getattr(photo, column.name)
        for column in Photo.__table__.columns
        if column.name not in {"storage", "color", "phash", "dhash"}
    }


@router.get("/projects/{pid}")
def workspace(pid: int):
    with SessionLocal() as db:
        p = project(db, pid)
        photos = list(
            db.scalars(select(Photo).filter_by(project_id=pid).order_by(Photo.id))
        )
        groups = list(
            db.scalars(select(Group).filter_by(project_id=pid).order_by(Group.id))
        )
        insights = {
            i.photo_id: dict(**i.signals, score=i.score)
            for i in db.scalars(
                select(Insight).options(defer(Insight.vector)).filter_by(project_id=pid)
            )
        }
        return dict(
            ai_models=vision.ENABLED,
            votes=db.scalar(
                select(func.count()).select_from(Vote).filter_by(project_id=pid)
            ),
            project=summary(p),
            photos=[dict(**photo_info(ph), ai=insights.get(ph.id)) for ph in photos],
            groups=groups,
        )


@router.get("/projects/{pid}/photos/{photo_id}")
def preview(pid: int, photo_id: int, large: bool = False):
    with SessionLocal() as db:
        p = project(db, pid)
        ph = db.scalar(select(Photo).filter_by(id=photo_id, project_id=pid))
        if not ph:
            raise HTTPException(404, "Photo not found.")
        path = file_path(p, ph).with_suffix(".preview.jpg" if large else ".thumb.jpg")
        if not path.is_file() or path.is_symlink():
            raise HTTPException(404, "Preview unavailable.")
        return FileResponse(path, media_type="image/jpeg")


@router.post("/projects/{pid}/process")
def process(pid: int):
    with jobs.mutation, SessionLocal() as db:
        p = project(db, pid)
        return jobs.schedule(pid, folder(p))


@router.get("/projects/{pid}/status")
def status(pid: int):
    with SessionLocal() as db:
        project(db, pid)
        return db.scalar(
            select(Job).filter_by(project_id=pid).order_by(Job.id.desc()).limit(1)
        )


@router.post("/projects/{pid}/cancel")
def cancel(pid: int):
    with jobs.mutation:
        jobs.stop(pid)
        return status(pid)


@router.post("/projects/{pid}/selection")
def selection(pid: int, payload: Selection, confirm: bool = False):
    action = payload.action
    if action == "trash" and not confirm:
        raise HTTPException(400, "Review and confirm selected photos first.")
    with jobs.mutation, SessionLocal.begin() as db:
        p = project(db, pid)
        jobs.require_idle(pid)
        ids = set(payload.photo_ids)
        photos = list(
            db.scalars(
                select(Photo)
                .filter_by(project_id=pid, trashed=action == "restore")
                .where(Photo.id.in_(ids))
            )
        )
        if len(photos) != len(ids):
            raise HTTPException(409, "Selection changed. Refresh the project first.")
        for ph in photos:
            if action in ("keep", "unkeep"):
                ph.kept = action == "keep"
            else:
                if action == "restore":
                    file_path(p, ph)
                ph.trashed = action == "trash"
        if action in ("restore", "trash"):
            db.flush()
            jobs.regroup(db, pid)
        return dict(updated=len(photos), freed_bytes=0)


@router.get("/projects/{pid}/export")
def export(pid: int, manifest: bool = False):
    with SessionLocal() as db:
        p = project(db, pid)
        photos = list(
            db.scalars(
                select(Photo)
                .filter_by(project_id=pid, kept=True, trashed=False)
                .order_by(Photo.id)
            )
        )
        if not photos:
            raise HTTPException(400, "Mark photos to keep first.")
        if manifest:
            return [photo_info(ph) for ph in photos]
        archive = ZipStream()
        for ph in photos:
            path = file_path(p, ph)
            safe = re.sub(r'[<>:"/\\|?*]', "_", ph.filename)
            archive.add_path(str(path), arcname=f"{ph.id}-{safe}")
        return StreamingResponse(
            iter(archive),
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="Sequoia-{pid}.zip"'
            },
        )


@router.get("/projects/{pid}/similar/{photo_id}")
def similar(pid: int, photo_id: int):
    with SessionLocal() as db:
        project(db, pid)
        rows = list(
            db.scalars(
                select(Insight)
                .join(Photo, Photo.id == Insight.photo_id)
                .where(
                    Insight.project_id == pid,
                    Photo.trashed.is_(False),
                    Photo.status == "analyzed",
                )
            )
        )
        result = ranking.neighbors(rows, photo_id)
        if result is None:
            raise HTTPException(404, "Analyze with an embedding model first.")
        return result


@router.post("/projects/{pid}/preferences")
def preference(pid: int, winner: int, other: int):
    with jobs.mutation, SessionLocal.begin() as db:
        project(db, pid)
        jobs.require_idle(pid)
        rows = list(
            db.scalars(
                select(Insight)
                .join(Photo, Photo.id == Insight.photo_id)
                .where(
                    Insight.project_id == pid,
                    Photo.trashed.is_(False),
                    Photo.status == "analyzed",
                    Photo.id.in_([winner, other]),
                )
            )
        )
        if len(rows) != 2 or ranking.signature(rows[0]) != ranking.signature(rows[1]):
            raise HTTPException(
                409, "Select two active frames analyzed with the same embedding models."
            )
        db.merge(
            Vote(
                project_id=pid,
                low=min(winner, other),
                high=max(winner, other),
                winner=winner,
            )
        )
        db.flush()
        jobs.regroup(db, pid)
    return {"preferred": winner}


@router.delete("/projects/{pid}/preferences")
def reset_preferences(pid: int):
    with jobs.mutation, SessionLocal.begin() as db:
        project(db, pid)
        jobs.require_idle(pid)
        db.execute(delete(Vote).filter_by(project_id=pid))
        jobs.regroup(db, pid)
    return {"reset": True}
