"""Opt-in local inference. Only the analysis worker loads model weights."""

import atexit
import logging
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from app.config import DATA

MODELS = Path(os.environ.get("SEQUOIA_MODELS", DATA / "models"))
OPTIONS = ("eff", "clip", "dino", "face", "nima", "musiq")
ENABLED = [
    key for key in OPTIONS if key in os.getenv("SEQUOIA_AI", "").lower().split(",")
]
PROVIDER = os.getenv("SEQUOIA_PROVIDER", "torch").lower()


def unit(x):
    x = np.asarray(x, dtype=np.float32).reshape(-1)
    norm = np.linalg.norm(x)
    if not np.isfinite(norm) or norm < 1e-8:
        raise ValueError("Invalid embedding")
    return x / norm


def expressions(faces):
    if not faces:
        return {"faces": 0}
    values = [{c.category_name: c.score for c in face} for face in faces]

    def bilateral(v, key):
        return (v[key + "Left"] + v[key + "Right"]) / 2

    return {
        "faces": len(values),
        "closed": sum(
            min(v["eyeBlinkLeft"], v["eyeBlinkRight"]) >= 0.55 for v in values
        ),
        "smile": round(max(bilateral(v, "mouthSmile") for v in values), 3),
        "jaw_open": round(max(v["jawOpen"] for v in values), 3),
    }


def efficient():
    import torch
    from torchvision.models import efficientnet_b0

    model = efficientnet_b0(weights=None)
    model.load_state_dict(
        torch.load(MODELS / "eff.pth", map_location="cpu", weights_only=True)
    )
    model.classifier = torch.nn.Identity()
    return model.eval()


def device():
    import torch

    return (
        "cuda"
        if torch.cuda.is_available() and os.getenv("SEQUOIA_DEVICE") != "cpu"
        else "cpu"
    )


def load(key):
    if key == "face":
        import mediapipe as mp

        vision = mp.tasks.vision
        detector = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(
                    model_asset_path=str(MODELS / "face.task")
                ),
                num_faces=10,
                output_face_blendshapes=True,
            )
        )

        atexit.register(detector.close)

        def face(image):
            frame = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.array(image))
            return expressions(detector.detect(frame).face_blendshapes)

        return face, "MediaPipe"
    if key == "eff" and PROVIDER != "torch":
        import onnxruntime as ort

        providers = {
            "cpu": "CPUExecutionProvider",
            "cuda": "CUDAExecutionProvider",
            "tensorrt": "TensorrtExecutionProvider",
        }
        if (
            PROVIDER not in providers
            or providers[PROVIDER] not in ort.get_available_providers()
        ):
            raise RuntimeError("Requested execution provider unavailable")
        order = [providers[PROVIDER]]
        if (
            PROVIDER == "tensorrt"
            and "CUDAExecutionProvider" in ort.get_available_providers()
        ):
            order.append("CUDAExecutionProvider")
        options = ort.SessionOptions()
        options.intra_op_num_threads = min(4, os.cpu_count() or 1)
        session = ort.InferenceSession(
            str(MODELS / "eff.onnx"), sess_options=options, providers=order
        )
        from torchvision.models import EfficientNet_B0_Weights

        transform = EfficientNet_B0_Weights.DEFAULT.transforms()
        return lambda image: session.run(
            None, {"image": transform(image).unsqueeze(0).numpy()}
        )[0], session.get_providers()[0]
    import torch

    target = device()
    if key == "eff":
        from torchvision.models import EfficientNet_B0_Weights

        net = efficient().to(target)
        preprocess = EfficientNet_B0_Weights.DEFAULT.transforms()

        @torch.inference_mode()
        def embed(image):
            return net(preprocess(image).unsqueeze(0).to(target)).cpu().numpy()

        return embed, "torch/" + target
    if key in ("dino", "clip"):
        from transformers import (
            AutoImageProcessor,
            CLIPVisionModelWithProjection,
            Dinov2Model,
        )

        path = MODELS / key
        processor = AutoImageProcessor.from_pretrained(
            path, local_files_only=True, use_fast=False
        )
        cls = Dinov2Model if key == "dino" else CLIPVisionModelWithProjection
        model = (
            cls.from_pretrained(
                path,
                local_files_only=True,
                use_safetensors=key == "dino",
                weights_only=True,
            )
            .eval()
            .to(target)
        )

        @torch.inference_mode()
        def feature(image):
            inputs = processor(images=image, return_tensors="pt").to(target)
            output = model(**inputs)
            return (
                (
                    output.image_embeds
                    if key == "clip"
                    else output.last_hidden_state[:, 0]
                )
                .cpu()
                .numpy()
            )

        return feature, "torch/" + target
    import pyiqa
    from torchvision.transforms.functional import to_tensor

    metric = pyiqa.create_metric(key, device=torch.device(target))

    @torch.inference_mode()
    def quality(image):
        frame = image.copy()
        frame.thumbnail((512, 512))
        value = metric(to_tensor(frame).unsqueeze(0).to(target)).item()
        if not np.isfinite(value):
            raise ValueError("Invalid quality estimate")
        return round(value, 3)

    return quality, "torch/" + target


@lru_cache(maxsize=None)
def get_model(key):
    try:
        return load(key)
    except Exception:
        logging.exception("Cannot load %s. Check AI setup and restart.", key)
        return None


def infer(path):
    info = {"providers": {}, "failed": []}
    vectors = []
    with Image.open(path.with_suffix(".preview.jpg")) as source:
        image = source.convert("RGB")
    for key in ENABLED:
        model = get_model(key)
        if model:
            try:
                predict, provider = model
                value = predict(image)
                if key in ("eff", "dino", "clip"):
                    vectors.append(unit(value))
                elif key == "face":
                    info.update(value)
                else:
                    info[key] = value
                info["providers"][key] = provider
                continue
            except Exception:
                logging.exception("Inference failed for %s", key)
        info["failed"].append(key)
    vector = unit(np.concatenate(vectors)).tobytes() if vectors else None
    return info, vector


def track(counts):
    if os.getenv("SEQUOIA_MLFLOW") != "1":
        return
    try:
        os.environ["MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR"] = "false"
        os.environ["MLFLOW_ENABLE_TELEMETRY"] = "false"
        os.environ["MLFLOW_ALLOW_FILE_STORE"] = "true"
        from mlflow.tracking import MlflowClient

        client = MlflowClient(tracking_uri=(DATA / "mlruns").as_uri())
        experiment = client.get_experiment_by_name("Sequoia")
        eid = (
            experiment.experiment_id
            if experiment
            else client.create_experiment("Sequoia")
        )
        rid = client.create_run(eid).info.run_id
        client.log_param(rid, "models", ",".join(ENABLED) or "classic")
        client.log_param(rid, "requested_provider", PROVIDER)
        for k, v in counts.items():
            client.log_metric(rid, k, float(v))
        client.set_terminated(rid)
    except Exception:
        logging.exception("Local MLflow logging failed")
