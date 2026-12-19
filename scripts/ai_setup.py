"""Download selected public weights and run inference checks before starting Sequoia."""

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.core import vision

FILES = {
    "eff": (
        "eff.pth",
        "https://download.pytorch.org/models/efficientnet_b0_rwightman-7f5810bc.pth",
        "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934",
    ),
    "face": (
        "face.task",
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
        "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff",
    ),
}
HUB = {
    "clip": ("openai/clip-vit-base-patch32", "pytorch_model.bin"),
    "dino": ("facebook/dinov2-small", "model.safetensors"),
}


def download(key):
    root = vision.MODELS
    root.mkdir(parents=True, exist_ok=True)
    if key in HUB:
        from huggingface_hub import snapshot_download

        repo, weight = HUB[key]
        snapshot_download(
            repo,
            local_dir=root / key,
            allow_patterns=["config.json", "preprocessor_config.json", weight],
        )
    elif key in FILES:
        name, url, digest = FILES[key]
        target = root / name
        if (
            target.exists()
            and hashlib.sha256(target.read_bytes()).hexdigest() == digest
        ):
            return
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            path = Path(tmp) / name
            with (
                urllib.request.urlopen(url, timeout=120) as response,
                path.open("wb") as f,
            ):
                shutil.copyfileobj(response, f)
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Checksum mismatch for {name}")
            os.replace(path, target)


def export_onnx():
    import onnxruntime as ort
    import torch

    model = vision.efficient()
    x = torch.linspace(-1, 1, 3 * 224 * 224).reshape(1, 3, 224, 224)
    path = vision.MODELS / "eff.onnx"
    with tempfile.TemporaryDirectory(dir=vision.MODELS) as tmp:
        output = Path(tmp) / "eff.onnx"
        torch.onnx.export(
            model,
            x,
            str(output),
            input_names=["image"],
            output_names=["embedding"],
            opset_version=17,
            dynamo=False,
        )
        session = ort.InferenceSession(str(output), providers=["CPUExecutionProvider"])
        with torch.no_grad():
            np.testing.assert_allclose(
                session.run(None, {"image": x.numpy()})[0],
                model(x).numpy(),
                atol=1e-4,
                rtol=1e-3,
            )
        del session
        os.replace(output, path)
    print("ONNX CPU parity passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+", choices=vision.OPTIONS)
    parser.add_argument(
        "--onnx",
        action="store_true",
        help="Export EfficientNet after checking CPU parity",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Skip explicit downloads and check local installations",
    )
    args = parser.parse_args()
    if args.onnx and "eff" not in args.models:
        parser.error("--onnx requires eff")
    failures = []
    for key in args.models:
        try:
            if not args.check:
                download(key)
            if key == "eff" and args.onnx:
                export_onnx()
            predict, provider = vision.load(key)
            sample = predict(Image.new("RGB", (384, 384), "gray"))
            if key in ("eff", "clip", "dino"):
                vision.unit(sample)
            print(key, provider, "OK", flush=True)
            del predict
        except Exception as exc:
            print(key, "failed", exc, file=sys.stderr)
            failures.append(key)
    if failures:
        sys.exit("Check dependencies and weights for " + ", ".join(failures))
    print("SEQUOIA_AI=" + ",".join(args.models))


if __name__ == "__main__":
    main()
