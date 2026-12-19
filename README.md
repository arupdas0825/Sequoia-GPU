# Sequoia

**Review wedding and event photos on your own computer.** Sequoia groups related shots, flags possible blur and lets you compare frames side by side. You decide what to keep. The export contains the original files you selected.

[Download the Codex skill](https://raw.githubusercontent.com/arupdas0825/Sequoia-GPU/main/website/downloads/sequoia.zip) · [Run from source](#quick-start) · [Review a shoot](#review-a-shoot) · [Supported files](#supported-files) · [Troubleshooting](#troubleshooting)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Docs/images/sequoia-dark.jpg">
  <img src="Docs/images/sequoia-light.jpg" alt="Sequoia dashboard showing five analyzed photos, one exact group, one near group, and two photos marked to keep." width="100%">
</picture>

*In this shoot, the JPEG preview scores slightly higher than the skyline RAW. Sequoia suggests the JPEG, but the photographer keeps the RAW for editing. Only photos marked **Kept** go into the export.*

## AI-assisted review

Select two analyzed frames and choose **Compare → Prefer this frame**. Sequoia learns from your choices within that project. Sort by **Review score** to see the adjusted ranking. Keep and export decisions remain yours.

| Optional capability | Technology |
| --- | --- |
| Find related frames | EfficientNet-B0, CLIP, DINOv2 and FAISS |
| Check blinks and facial movements | MediaPipe Face Landmarker |
| Estimate photo quality | NIMA and MUSIQ |
| Learn project preferences | Pairwise logistic ranking |
| Run and measure inference | PyTorch, ONNX Runtime, optional TensorRT and local MLflow |

[Install models and understand the scores](Docs/ai.md) · [Skill setup for local AI](Docs/ai.md#codex-skill-users)

## Choose how to start

| I want to… | Start here | What I need |
| --- | --- | --- |
| Scan a folder from a Codex prompt | [Install the skill](#install-the-codex-skill) | Local Codex and 64-bit Python 3.12. The ZIP includes the interface. |
| Pick photos in a browser without Codex | [Run the standalone app](#quick-start) | 64-bit Python 3.12 and Node.js 22.12+ with npm |
| Share instructions with other photographers | [Publish the bilingual guide](Docs/website.md) | Deploy the `website/` directory to Vercel. [Preview the Bengali mobile layout](Docs/images/guide-mobile-bn.jpg). |

Both local options work on CPU. [NVIDIA CUDA](#enable-cuda) is optional. The public guide hosts instructions and downloads. Photo processing runs on the computer where you start Sequoia.

## Install the Codex skill

[Download Sequoia for Codex](https://raw.githubusercontent.com/arupdas0825/Sequoia-GPU/main/website/downloads/sequoia.zip) · [SHA-256](website/downloads/sequoia.zip.sha256) · [Skill source](skills/sequoia) · [Public guide and Vercel setup](Docs/website.md)

Use **local Codex** on the computer holding your photos, with **64-bit Python 3.12**, pip and venv. The skill ZIP includes the built interface. The first setup needs internet to install Python dependencies.

1. Extract the ZIP. Place the `sequoia` folder in `~/.agents/skills/` on macOS or Linux, or `%USERPROFILE%\.agents\skills\` on Windows. Create the parent directories if needed. The final path ends in `skills/sequoia/SKILL.md`.
2. Restart Codex and ask it to start the workspace.

   > $sequoia Set up and start my local photo workspace. Check CUDA and give me the local link.

3. Open <http://127.0.0.1:8765> while the service is running. Import photos in the app or ask Codex to analyze a specific shoot. Replace the example path with your own.

   > $sequoia Scan "~/Pictures/Wedding" as a new project and summarize the groups. Leave all keep decisions to me.

Each scan creates a new project. To resume an existing shoot, use the project ID from its local URL. For example, a URL ending in `/projects/7/dashboard` identifies project 7.

> $sequoia Report on project 7. Summarize the match groups, failed photos and CUDA usage, then give me the review link.

Prefer to keep folder paths out of chat? Use **Upload Photos** in the local workspace. See [skill operations](skills/sequoia/references/operations.md) for storage settings, CUDA compilation and recovery.

## Quick start

Use **64-bit Python 3.12**, **Node.js 22.12 or later** with npm, and a modern browser. CPU mode works without an NVIDIA GPU. Allow enough disk space for a copy of the shoot and its previews.

[Download the source ZIP](https://github.com/arupdas0825/Sequoia-GPU/archive/refs/heads/main.zip) and extract it to a writable folder, or clone the repository.

```sh
git clone https://github.com/arupdas0825/Sequoia-GPU.git
cd Sequoia-GPU
```

### Windows

Double-click [Start-Sequoia.cmd](Start-Sequoia.cmd). The first launch creates a Python virtual environment, installs dependencies, and builds the interface. Make sure both `python` and `npm` are on your PATH.

<details>
<summary>Manual installation in Windows Command Prompt</summary>

Run these commands from the repository root.

```bat
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r backend\requirements.txt
cd frontend
call npm ci
call npm run build
cd ..
python scripts\start.py
```

</details>

### Linux and macOS

Run these commands from the repository root.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python scripts/start.py
```

### Open the workspace

Once the terminal reports that startup is complete, open **<http://127.0.0.1:8765>**. Keep the terminal open while you work. Press **Ctrl+C** to stop the service.

For later sessions, use the Windows launcher or activate the virtual environment and run `python scripts/start.py`. After updating the source, repeat the dependency installation and frontend build steps. The launcher reuses existing builds.

## Review a shoot

1. **Create a project.** Choose any name. The event date is optional.
2. **Import photos.** Click **Upload Photos** and choose individual files or a folder. Stay on the page until the last batch finishes. You can pause between batches, retry a failed request, and inspect rejected files.
3. **Run analysis.** Open **Processing** and select **Start analysis**. You can browse other pages while the job runs. Run analysis again after importing more photos.
4. **Compare frames.** Open **Duplicates** for exact and near matches, or **Group Review** for all match types. Select two photos and choose **Compare** to inspect them side by side.
5. **Export your picks.** Mark favorites with **Keep**, check the **Kept** filter on the dashboard, then choose **Export kept**. The ZIP preserves the imported file bytes and prefixes filenames with unique IDs to prevent collisions.

### Example wedding shoot

In this 14-photo sample, Sequoia found one exact group and one near group. The photographer marked three photos to keep. Open any screenshot to inspect the controls.

| Find matches | Compare two frames | Check the export |
| :---: | :---: | :---: |
| [![Group Review showing match suggestions](website/assets/tour/review.jpg)](website/assets/tour/review.jpg) | [![Two wedding photos in the comparison view](website/assets/tour/compare.jpg)](website/assets/tour/compare.jpg) | [![Dashboard filtered to the three kept photos](website/assets/tour/export.jpg)](website/assets/tour/export.jpg) |

### Reading the results

| Group | How Sequoia finds it | What to check |
| --- | --- | --- |
| Exact copies | Matching SHA-256 file hashes | Which filename and folder you want to retain |
| Near duplicates | Closely matching perceptual hashes and colors | Resolution, compression, and RAW versus JPEG |
| Visually similar | A wider range of hash and color differences | Changes in expression, pose, or framing |
| Burst candidates | Same camera model and capture times within three seconds | Timing and subject movement |

A frame can appear in more than one group. Use group counts to plan your review. Adding them together can overstate how many photos are duplicates.

The quality estimate combines **55% sharpness, 30% exposure, and 15% contrast**. An OpenCV detector estimates frontal face counts for filtering. Face counts do not affect the score. Intentional softness, grain, or dramatic lighting can change the ranking. Inspect critical detail at full resolution in your editor before delivery.

See the [review guide](Docs/design.md) for thresholds, tie-breaking, and the meaning of similarity percentages.

### Supported files

| File type | Extensions | Decoder |
| --- | --- | --- |
| Standard images | `.jpg`, `.jpeg`, `.png`, `.webp`, `.tif`, `.tiff` | Pillow |
| Camera RAW | `.dng`, `.cr2`, `.cr3`, `.arw`, `.nef` | rawpy and LibRaw |

Each file must decode successfully and fit within **256 MiB** and **110 megapixels**. RAW compatibility depends on the camera model. The dashboard loads thumbnails on demand and opens larger previews for inspection.

## Enable CUDA

The optional C++/CUDA library accelerates RGB-to-grayscale conversion, Laplacian filtering, and histogram generation. Decoding, hashing, face detection, scoring, and grouping run on the CPU.

Install a compatible NVIDIA driver, the CUDA Toolkit, CMake 3.18 or newer, and a supported C++ compiler. On Windows, install Visual Studio with the **Desktop development with C++** workload and CUDA integration.

If you installed the Codex skill, follow the [skill GPU instructions](skills/sequoia/references/operations.md#optional-gpu). For a source installation, stop Sequoia and build the library from the repository root. The command below targets the **GeForce GTX 1650**. For another GPU, set `CMAKE_CUDA_ARCHITECTURES` to its compute capability without the decimal point.

```sh
cmake -S cuda-engine -B cuda-engine/build -DCMAKE_CUDA_ARCHITECTURES=75 -DCMAKE_BUILD_TYPE=Release
cmake --build cuda-engine/build --config Release
```

Restart Sequoia. The service runs the kernels on a test image and checks the output against the CPU implementation. If the library or driver is unavailable, or the check fails, Sequoia uses CPU mode.

- **CUDA Benchmarks** shows device availability and the reason for fallback. **Run benchmark** measures the three operations together on a synthetic frame, including GPU memory allocation and transfers.
- **Processing** reports how many photos actually used CUDA in a job. Use this count to verify acceleration on your own shoot.

The GTX 1650 is the build target. Performance on a physical 4 GB card remains unverified. See [hardware verification](Docs/verification.md#hardware-verification) for the test procedure.

## Data safety

Sequoia stores managed copies, previews and a SQLite database together. The default location depends on how you started the app.

| Installation | Default project storage |
| --- | --- |
| Codex skill | `~/.sequoia/projects` in your user account |
| Standalone app | `.sequoia/` in the repository root |

To use another drive, set `SEQUOIA_DATA` to a private absolute directory before startup. Changing this setting opens a different workspace. Stop the service before moving or backing up the entire directory.

| Action | Effect on local project data |
| --- | --- |
| **Move to Trash** | Hides the confirmed selection and keeps the files on disk. No space is freed. |
| **Dashboard → Trash → Restore** | Returns the selected copies to the project with their previous keep decisions. |
| **Delete Project** | Stops active analysis and permanently removes that project's copies, previews, Trash, and database records after confirmation. |

**Keep the service on localhost.** Sequoia is designed for one user and one service process per data directory. It has no account-based access controls. Import trusted files and keep a separate backup of your originals.

If you used the earlier prototype, create a fresh project and import the original photos. Its database uses a different schema.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| The workspace will not open | Start the service on the computer running your browser. Wait for startup to finish, then open <http://127.0.0.1:8765>. Keep the terminal open. |
| My project list is empty after switching installations | Check the [storage locations](#data-safety) and `SEQUOIA_DATA` before importing again. Start with the same library you used for the original import. |
| An import stopped partway through | Open the existing project and check which files arrived. Add the missing files with **Upload Photos**, then run analysis again. |
| A RAW photo is missing | Check the import rejection list, the [file limits](#supported-files) and LibRaw support for your camera. For photos that imported but failed analysis, use the **Failed** filter. |
| Processing shows zero CUDA frames | Check **CUDA Benchmarks** for the fallback reason. After [building the library](#enable-cuda), restart Sequoia and run a new analysis. |

## Development

The [React and TypeScript interface](frontend/src) talks to a [FastAPI service](backend/app) on port 8765. A single background worker processes frames one at a time and calls the [native CUDA library](cuda-engine) when available.

For live frontend changes, start Sequoia, then run `npm --prefix frontend run dev` from the repository root in a second terminal. Open [the Vite development server](http://127.0.0.1:5173). It forwards API requests to the local service.

### Run checks

With the virtual environment active, run the following from the repository root.

```sh
python -m pip install -r backend/requirements-test.txt
python -m pytest -q
npm --prefix frontend run build
npm --prefix frontend audit
```

The optional RAW test needs a `RAW_SAMPLES` directory. The [verification guide](Docs/verification.md) covers the sample files and the Chromium workflow test.

[Architecture](Docs/architecture.md) · [Local API reference](http://127.0.0.1:8765/docs) · [Report an issue](https://github.com/arupdas0825/Sequoia-GPU/issues)

## License and credits

Sequoia is distributed under the [MIT License](LICENSE). The light and dark dashboard screenshots use [CC0](https://creativecommons.org/publicdomain/zero/1.0/) camera samples from [raw.pixls.us](https://raw.pixls.us/). The wedding walkthrough uses [Unsplash photography](website/assets/credits.txt).
