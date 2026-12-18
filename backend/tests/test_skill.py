"""Ensure that the public skill matches its sources and only scans chosen photos."""

import hashlib
from pathlib import Path
from zipfile import ZipFile

import pytest
from skills.sequoia.scripts import sequoia

ROOT = Path(__file__).resolve().parents[2]


def test_release_contents():
    path = ROOT / "website/downloads/sequoia.zip"
    checksum = path.with_suffix(".zip.sha256").read_text().split()[0]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == checksum
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            assert name.startswith("sequoia/") and ".." not in Path(name).parts
            assert Path(name).suffix not in {
                ".pyc",
                ".env",
                ".db",
                ".so",
                ".dll",
                ".sqlite",
            }
            if name.startswith("sequoia/runtime/"):
                filename = name.removeprefix("sequoia/runtime/")
                if filename.startswith(("licenses/", "frontend/dist/")):
                    continue
                source = ROOT / filename
            else:
                source = ROOT / "skills" / name
            assert (
                archive.read(name).decode().splitlines()
                == source.read_text(encoding="utf-8").splitlines()
            )
        assert "sequoia/SKILL.md" in archive.namelist()
        assert "sequoia/runtime/frontend/dist/index.html" in archive.namelist()


def test_scan_boundaries(tmp_path, monkeypatch):
    shoot = tmp_path / "event"
    (shoot / "card").mkdir(parents=True)
    (shoot / ".hidden").mkdir()
    for name in (
        "card/প্রথম.NEF",
        ".extra.jpg",
        "a.jpg",
        ".hidden/photo.png",
        "notes.txt",
    ):
        (shoot / name).touch()
    assert [name for _, name in sequoia.photos(shoot)] == ["a.jpg", "card/প্রথম.NEF"]
    monkeypatch.setattr(sequoia, "DATA", shoot / "managed")
    with pytest.raises(SystemExit):
        list(sequoia.photos(shoot))


def test_no_following_symlinks(tmp_path):
    shoot = tmp_path / "event"
    shoot.mkdir()
    photo = tmp_path / "other.jpg"
    photo.touch()
    try:
        (shoot / "alias.jpg").symlink_to(photo)
        (shoot / "outside").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("Symlinks unavailable on this system")
    assert not list(sequoia.photos(shoot))
