"""Serve the built Sequoia workspace locally, using a single process."""

import os
import sys
from pathlib import Path

import uvicorn

root = Path(__file__).resolve().parents[1]
if not (root / "frontend" / "dist" / "index.html").is_file():
    sys.exit("Build the frontend first. In frontend run npm ci and npm run build.")
sys.path.insert(0, str(root / "backend"))
os.environ.setdefault("OMP_NUM_THREADS", "4")
if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8765, workers=1)
