# Sequoia-GPU

Sequoia helps photographers sort a shoot on their own computer. Import a folder or a selection of files, compare related frames, and export the photos you decide to keep. The interface runs in your browser. A local FastAPI service handles the files, quality analysis and optional NVIDIA CUDA kernels.

## Start on Windows

Install 64-bit Python 3.12 and Node.js 22.12+ with npm on your PATH. Extract or clone the repository to a writable folder. Double-click **Start-Sequoia.cmd**. The first launch sets up a virtual environment and builds the web interface. After startup, open **[127.0.0.1:8765](http://127.0.0.1:8765)**. Keep the terminal running. Press Ctrl+C to stop.

The Windows launcher reuses installed packages and the built frontend. After updating the source, run the manual installation and build steps again.

## Manual setup on Windows, Linux or macOS

Use a terminal in the repository root. Use the Python 3.12 executable for the first command. On Windows, replace the activation line with `.venv\Scripts\activate.bat` in Command Prompt.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd frontend
npm ci
npm run build
cd ..
python scripts/start.py
```

Open [the local workspace](http://127.0.0.1:8765). After setup, only the activated environment and the final command are needed. For frontend development run `npm run dev` in `frontend` with the API running. The Vite server on 127.0.0.1:5173 proxies /api to port 8765.

## Review a shoot

1. Create a named project. The date is optional.
2. Use **Upload Photos** to pick files or a folder. Stay on Upload until the last batch finishes. Pause and retry work on this page. If you leave, completed batches remain stored.
3. In **Processing**, start analysis. You can navigate away during analysis and check progress later. Run again after importing new files.
4. In **Dashboard**, inspect technical scores, filter photos and search by path. **Duplicates** shows exact and near matches. **Group Review** also includes visually related frames and potential bursts. Select two frames to compare.
5. Mark favorites with **Keep**. **Export kept** streams their original bytes in a ZIP with unique ID prefixes to avoid filename collisions.
6. Select files or groups and review the exact list before moving anything to Trash. Restore from **Dashboard → Trash**.

## Local data and safety

- JPEG, PNG, WebP and TIFF use Pillow. DNG, CR2, CR3, ARW and NEF use rawpy/LibRaw. Support varies by camera. Each file must decode before import. The limits are 256 MiB and 110 megapixels per file.
- Sequoia stores managed copies, previews and SQLite data under `.sequoia/`. Set `SEQUOIA_DATA` to an absolute private directory before startup to change the location. Budget space for the copies and previews. Close the service before backing up the entire directory.
- Trash is reversible and frees **0 bytes**. **Delete Project** permanently removes the project's managed files, including Trash, and its database records after confirmation. Original source folders are never modified.
- The previous prototype database is separate. Start a fresh workspace and import the source photos. Do not copy legacy database files into the new directory.
- This is a single-user loopback application. Keep it on localhost, use one worker per data directory, and import trusted files. It has no network accounts or remote database. API documentation is at [local /docs](http://127.0.0.1:8765/docs).

## Optional CUDA

Use a compatible NVIDIA driver, CUDA toolkit, CMake 3.18+ and a supported C++ compiler. On Windows use Visual Studio with Desktop development with C++ and CUDA integration. Stop Sequoia, then run from the repository root.

```sh
cmake -S cuda-engine -B cuda-engine/build -DCMAKE_CUDA_ARCHITECTURES=75 -DCMAKE_BUILD_TYPE=Release
cmake --build cuda-engine/build --config Release
python scripts/start.py
```

Architecture 75 targets the GTX 1650. Adjust the architecture for other cards. The service checks the shared library against CPU output at startup. **CUDA Benchmarks** reports the reason if CUDA is unavailable and can measure local timings. CPU fallback requires no CUDA installation. Only RGB conversion, the Laplacian filter and the exposure histogram use CUDA. Hashing, decoding, face detection, ranking and grouping run on CPU.

See [implementation notes](Docs/architecture.md), [review guide](Docs/design.md) and [verification](Docs/verification.md). MIT license.
