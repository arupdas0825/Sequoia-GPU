# Verification

With a Python 3.12 environment active, run the following from the root.

```sh
python -m pip install -r backend/requirements-test.txt
cd backend
python -m pytest -q
cd ../frontend
npm ci
npm run build
npm audit
```

The tests use disposable storage. For the optional RAW integration test, set `RAW_SAMPLES` to a directory containing a readable file for each of .cr2, .cr3, .nef, .arw and .dng using lowercase extensions. The test suite exercises actual file imports, job results, corrupt inputs, storage rollback, project isolation, cancellation, Trash, restore, ZIP export and CPU fallback.

## Browser test

Run the built service with an empty disposable data directory. From a second terminal in the root with the environment active, run the commands below. Alternatively set `CHROMIUM` to a compatible browser executable and skip the browser download.

```sh
python -m pip install playwright
python -m playwright install chromium
python scripts/browser_test.py
```

The script creates a temporary project, imports a nested folder and another individual file, reviews multiple groups, downloads a ZIP, verifies Trash and restore, checks mobile layout, runs the benchmark and deletes the test project.

## Hardware verification

Build the shared library and restart the app. Check the CUDA Benchmarks screen, run the benchmark, then analyze a shoot. Confirm nonzero CUDA image counts and look for CUDA in the photo details. If the driver, kernel or parity test fails, the service shows a reason and uses CPU. Benchmark times include buffer allocation and copies. They exclude image decoding and downstream scoring.

Linux checks during development included a CUDA 13.2 build for sm_75, CPU fallback, real RAW samples from [raw.pixls.us](https://raw.pixls.us/) and 1,000 small synthetic PNG files. Those tests do not establish performance on a real wedding or an actual 4 GB GPU. No test photographs are distributed here.
