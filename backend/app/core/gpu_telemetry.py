"""Load the local CUDA bridge only after a parity check on real kernel output."""

import ctypes as ct
import os
import subprocess
from threading import Lock
from time import perf_counter

import numpy as np

from app.config import ROOT


def cpu_features(rgb):
    r, g, b = rgb.astype(np.float32).transpose(2, 0, 1)
    gray = (0.299 * r + 0.587 * g + 0.114 * b + 0.5).astype(np.uint8)
    g = gray.astype(np.float32)
    lap = np.zeros_like(g)
    lap[1:-1, 1:-1] = (
        g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] - 4 * g[1:-1, 1:-1]
    )
    return gray, lap, np.bincount(gray.ravel(), minlength=256)


class Accelerator:
    def __init__(self):
        self.lock = Lock()
        self.library = None
        self.name = None
        self.reason = "CUDA library is not installed."
        build = ROOT / "cuda-engine" / "build"
        filename = "sequoia_cuda.dll" if os.name == "nt" else "libsequoia_cuda.so"
        for path in [build / "Release" / filename, build / filename]:
            if not path.is_file():
                continue
            try:
                lib = ct.CDLL(str(path))
                lib.sequoia_features.argtypes = [
                    ct.c_void_p,
                    ct.c_int,
                    ct.c_int,
                    ct.c_void_p,
                    ct.c_void_p,
                    ct.c_void_p,
                ]
                lib.sequoia_error.argtypes = [ct.c_int]
                lib.sequoia_error.restype = ct.c_char_p
                lib.sequoia_device.restype = ct.c_char_p
                self.library = lib
                mono = np.arange(17 * 19, dtype=np.uint8).reshape(17, 19, 1)
                rgb = np.repeat(mono, 3, axis=2)
                if not all(
                    np.array_equal(a, b)
                    for a, b in zip(self._run(rgb), cpu_features(rgb))
                ):
                    raise RuntimeError("Kernel self-test failed")
                self.name = (lib.sequoia_device() or b"NVIDIA CUDA").decode()
                self.reason = None
                break
            except (OSError, AttributeError, RuntimeError) as exc:
                self.library = None
                self.reason = str(exc)

    def _run(self, rgb):
        h, w, channels = rgb.shape
        if channels != 3 or rgb.dtype != np.uint8 or not rgb.flags.c_contiguous:
            raise ValueError("Expected packed RGB bytes")
        gray = np.empty((h, w), np.uint8)
        lap = np.empty((h, w), np.float32)
        hist = np.empty(256, np.uint32)
        code = self.library.sequoia_features(
            rgb.ctypes.data, w, h, gray.ctypes.data, lap.ctypes.data, hist.ctypes.data
        )
        if code:
            raise RuntimeError(self.library.sequoia_error(code).decode())
        return gray, lap, hist

    def calculate(self, rgb):
        with self.lock:
            if self.library:
                try:
                    return self._run(rgb), "CUDA"
                except RuntimeError as exc:
                    self.reason = str(exc)
                    self.library = None
        return cpu_features(rgb), "CPU"


accelerator = Accelerator()


def get_gpu_telemetry():
    data = dict(
        available=bool(accelerator.library),
        name=accelerator.name,
        reason=accelerator.reason,
        used=None,
        total=None,
        utilization=None,
    )
    if data["available"]:
        try:
            # Match the runtime device rather than reporting a different GPU's memory.
            output = subprocess.check_output(
                [
                    "nvidia-smi",
                    "--query-gpu=name,memory.used,memory.total,utilization.gpu",
                    "--format=csv,noheader,nounits",
                ],
                timeout=2,
                text=True,
            )
            matches = [
                line.split(",")
                for line in output.splitlines()
                if line.split(",")[0].strip() == data["name"]
            ]
            if len(matches) == 1:
                for key, value in zip(("used", "total", "utilization"), matches[0][1:]):
                    if value.strip().isdigit():
                        data[key] = int(value)
        except (OSError, subprocess.SubprocessError):
            pass
    return data


def benchmark():
    rgb = np.random.default_rng(42).integers(0, 256, (720, 1280, 3), dtype=np.uint8)
    result = {"resolution": "1280 × 720", "iterations": 8, "cuda_ms": None}
    for device in ["cpu", "cuda"]:
        if device == "cuda" and not accelerator.library:
            break
        start = perf_counter()
        for _ in range(result["iterations"]):
            if device == "cpu":
                cpu_features(rgb)
            elif accelerator.calculate(rgb)[1] != "CUDA":
                break
        else:
            result[device + "_ms"] = round(
                (perf_counter() - start) * 1000 / result["iterations"], 3
            )
    return {**result, "system": get_gpu_telemetry()}
