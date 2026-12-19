from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    URL,
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    create_engine,
    event,
    update,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATA

Base = declarative_base()
engine = create_engine(
    URL.create("sqlite", database=str(DATA / "sequoia.db")),
    connect_args={"check_same_thread": False, "timeout": 30},
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@event.listens_for(engine, "connect")
def configure(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")


def now():
    return datetime.now(UTC).isoformat()


def project_key():
    return Column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = {"sqlite_autoincrement": True}
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    event_date = Column(String)
    created_at = Column(String, default=now)
    storage = Column(String, unique=True, nullable=False)
    deleting = Column(Boolean, default=False)


class Photo(Base):
    __tablename__ = "photos"
    __table_args__ = {"sqlite_autoincrement": True}
    id = Column(Integer, primary_key=True)
    project_id = project_key()
    storage = Column(String, unique=True, nullable=False)
    relative_path = Column(String, nullable=False)
    filename = Column(String, nullable=False)
    file_size = Column(Integer)
    width = Column(Integer)
    height = Column(Integer)
    camera_model = Column(String)
    exif_datetime = Column(String)
    sha256 = Column(String)
    phash = Column(String)
    dhash = Column(String)
    color = Column(JSON)
    sharpness = Column(Float)
    exposure = Column(Float)
    contrast = Column(Float)
    quality = Column(Float)
    face_count = Column(Integer)
    blurry = Column(Boolean)
    device = Column(String)
    status = Column(String, default="pending")
    error = Column(String)
    kept = Column(Boolean, default=False)
    trashed = Column(Boolean, default=False)


class Batch(Base):
    __tablename__ = "batches"
    key = Column(String, primary_key=True)
    project_id = project_key()
    result = Column(JSON)


class Group(Base):
    __tablename__ = "groups"
    id = Column(Integer, primary_key=True)
    project_id = project_key()
    category = Column(String)
    members = Column(JSON)
    recommended = Column(Integer)
    similarity = Column(Float)
    rationale = Column(String)


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    project_id = project_key()
    status = Column(String, default="running")
    stage = Column(String, default="Reading photos")
    total = Column(Integer)
    done = Column(Integer, default=0)
    failed = Column(Integer, default=0)
    cuda = Column(Integer, default=0)
    started = Column(String, default=now)
    error = Column(String)


def init_db():
    DATA.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        db.execute(
            update(Job)
            .where(Job.status == "running")
            .values(
                status="interrupted", stage="Service restarted. Run analysis again."
            )
        )


class Insight(Base):
    __tablename__ = "insights"
    photo_id = Column(
        Integer, ForeignKey("photos.id", ondelete="CASCADE"), primary_key=True
    )
    project_id = project_key()
    signals = Column(JSON, nullable=False)
    vector = Column(LargeBinary)
    score = Column(Float)


class Vote(Base):
    __tablename__ = "preferences"
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True
    )
    low = Column(Integer, primary_key=True)
    high = Column(Integer, primary_key=True)
    winner = Column(Integer, nullable=False)
