"""Bootstrap Sequoia and drive the local review workspace without modifying originals."""

import argparse
import json
import os
import subprocess
import sys
import time
import uuid
import venv
from collections import Counter
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
ROOT = SKILL / "runtime" if (SKILL / "runtime").is_dir() else SKILL.parents[1]
HOME = (
    Path(os.environ.get("SEQUOIA_HOME", Path.home() / ".sequoia"))
    .expanduser()
    .resolve()
)
DATA = Path(os.environ.get("SEQUOIA_DATA", HOME / "projects")).expanduser().resolve()
ENV = HOME / "skill-venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
URL = "http://127.0.0.1:8765"
EXTENSIONS = set("jpg jpeg png tif tiff webp dng cr2 cr3 nef arw".split())


def setup():
    if sys.version_info < (3, 11) or sys.maxsize <= 2**32:
        sys.exit("Use 64-bit Python 3.12 to run setup.")
    if not (ROOT / "frontend/dist/index.html").is_file():
        sys.exit(
            "Missing interface. Extract the full release ZIP or build frontend first."
        )
    venv.create(ENV, with_pip=True)
    subprocess.run(
        [
            PYTHON,
            "-m",
            "pip",
            "install",
            "-r",
            ROOT / "backend/requirements.txt",
            "httpx>=0.28,<1",
        ],
        check=True,
    )
    print("Setup complete. Run serve to start the workspace.")


def photos(folder):
    if folder.is_symlink() or not folder.is_dir():
        sys.exit("Choose an existing photo folder, not a symbolic link.")
    folder = folder.resolve()
    if any(
        folder == p or folder.is_relative_to(p) or p.is_relative_to(folder)
        for p in (DATA, ENV)
    ):
        sys.exit(
            "Choose a dedicated shoot folder separate from the library and Python environment."
        )
    for root, dirs, files in os.walk(folder, followlinks=False):
        dirs[:] = sorted(
            d
            for d in dirs
            if not d.startswith(".") and not (Path(root) / d).is_symlink()
        )
        for name in sorted(files):
            path = Path(root) / name
            if name.startswith(".") or path.is_symlink() or not path.is_file():
                continue
            if path.suffix.lower()[1:] in EXTENSIONS:
                yield path, path.relative_to(folder).as_posix()


def scan(client, args):
    items = list(photos(args.folder.expanduser()))
    if not items:
        sys.exit("No supported photos found. No project created.")
    pid = (
        client.post("/projects", json={"name": args.name})
        .raise_for_status()
        .json()["id"]
    )
    print(f"Review project {pid} at {URL}/projects/{pid}/dashboard", flush=True)
    accepted = 0
    for path, relative in items:
        if any(c in relative for c in '"\\:') or any(ord(c) < 32 for c in relative):
            continue
        info = json.dumps({"key": str(uuid.uuid4()), "paths": [relative]})
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            if not 0 < size <= 256 * 1024**2:
                continue
            result = (
                client.post(
                    f"/projects/{pid}/upload",
                    data={"info": info},
                    files={"files": (path.name, stream, "application/octet-stream")},
                )
                .raise_for_status()
                .json()
            )
        accepted += result["accepted"]
    print(
        json.dumps(
            {"imported": accepted, "rejected_or_skipped": len(items) - accepted}
        ),
        flush=True,
    )
    if not accepted:
        sys.exit(
            "No usable images. Check file types, sizes, camera support and free space."
        )
    client.post(f"/projects/{pid}/process").raise_for_status()
    while (
        client.get(f"/projects/{pid}/status").raise_for_status().json()["status"]
        == "running"
    ):
        time.sleep(1)
    return pid


def report(client, pid):
    job = client.get(f"/projects/{pid}/status").raise_for_status().json() or {}
    data = client.get(f"/projects/{pid}").raise_for_status().json()
    active = [p for p in data["photos"] if not p["trashed"]]
    print(
        json.dumps(
            dict(
                project=pid,
                active=len(active),
                models=data.get("ai_models", []),
                preferences=data.get("votes", 0),
                model_failures=Counter(
                    key
                    for photo in active
                    for key in (photo.get("ai") or {}).get("failed", [])
                ),
                kept=sum(p["kept"] for p in active),
                analysis=Counter(p["status"] for p in active),
                groups=Counter(g["category"] for g in data["groups"]),
                last_job=job.get("status"),
                cuda_frames=job.get("cuda", 0),
                review=f"{URL}/projects/{pid}/review",
            ),
            indent=2,
        )
    )
    return job.get("status")


def in_environment(*args):
    # Windows execv does not quote arguments containing spaces.
    command = [str(PYTHON), *map(str, args)]
    if os.name == "nt":
        sys.exit(subprocess.call(command))
    os.execv(str(PYTHON), command)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup", help="Install the isolated Python environment")
    sub.add_parser("serve", help="Run the local workspace until Ctrl+C")
    sub.add_parser("status", help="Check the running server for CUDA availability")
    start = sub.add_parser(
        "scan", help="Copy a shoot into a new project, analyze and report"
    )
    start.add_argument("folder", type=Path)
    start.add_argument("--name", required=True)
    sub.add_parser("report", help="Summarize a project by ID").add_argument(
        "id", type=int
    )
    gpu = sub.add_parser("cuda", help="Build the optional NVIDIA library with CMake")
    gpu.add_argument(
        "architecture", type=int, help="Compute capability without the decimal point"
    )
    args = parser.parse_args()
    if args.command == "setup":
        return setup()
    if args.command == "cuda":
        src = ROOT / "cuda-engine"
        subprocess.run(
            [
                "cmake",
                "-S",
                src,
                "-B",
                src / "build",
                f"-DCMAKE_CUDA_ARCHITECTURES={args.architecture}",
                "-DCMAKE_BUILD_TYPE=Release",
            ],
            check=True,
        )
        return subprocess.run(
            ["cmake", "--build", src / "build", "--config", "Release"], check=True
        )
    if not PYTHON.is_file():
        sys.exit("Run setup first with Python 3.12.")
    if args.command == "serve":
        os.environ["SEQUOIA_DATA"] = str(DATA)
        in_environment(ROOT / "scripts/start.py")
    if Path(sys.prefix).resolve() != ENV.resolve():
        in_environment(Path(__file__).resolve(), *sys.argv[1:])
    import httpx

    try:
        with httpx.Client(
            base_url=URL + "/api", trust_env=False, follow_redirects=False, timeout=300
        ) as client:
            gpu = client.get("/system/gpu").raise_for_status().json()
            if not {"available", "name", "reason"} <= gpu.keys():
                sys.exit("Unexpected response. Verify the local Sequoia service.")
            if args.command == "status":
                print(
                    json.dumps(
                        {key: gpu[key] for key in ("available", "name", "reason")}
                    )
                )
                return
            pid = scan(client, args) if args.command == "scan" else args.id
            state = report(client, pid)
            if args.command == "scan" and state != "completed":
                sys.exit("Analysis incomplete. Check Processing before retrying.")
    except httpx.HTTPStatusError as exc:
        sys.exit(
            f"Local API returned {exc.response.status_code}. Check project ID, name and service status."
        )
    except (httpx.HTTPError, ValueError, KeyError):
        sys.exit(
            "Cannot reach Sequoia. Check serve on port 8765 and inspect existing imports before retrying."
        )


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
    except OSError as exc:
        sys.exit(
            f"Local operation failed ({exc.strerror}). Check permissions, dependencies and disk space."
        )
