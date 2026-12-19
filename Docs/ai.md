# Local AI review

Sequoia learns from explicit comparisons in a single project. It can also use pretrained vision models for finding similar scenes, checking facial movements and estimating image quality. You always control Keep, Trash and export.

![Dashboard ordered by review score after two explicit preferences](images/ai-review.jpg)

## Try the ranking without installing models

1. Analyze a project. For a project created with an older release, run analysis again to populate the new review data.
2. On the dashboard select two different frames, click **Compare**, then **Prefer this frame** under the one you favor. Compare shots where you have a clear preference. The opposite choice for the same pair replaces your previous vote.
3. Open **Review score** to see the adjusted order. Non-identical groups use that score for suggestions. **Top rated** still shows the original technical ranking. Exact copies still use import order.
4. Open **Review assistant → Reset preferences** to clear the project's votes. This leaves your kept photos alone.

## Install models from source

First complete the [standalone setup](../README.md#quick-start), then stop the server. Run these commands in the activated Python 3.12 environment from the repository root. For a CPU-only system consider installing a matching CPU pair of torch and torchvision from [PyTorch](https://pytorch.org/get-started/locally/) first. The CPU test configuration used PyTorch 2.7.1 and torchvision 0.22.1. Some Linux distributions also need libGLESv2 for MediaPipe (Debian package libgles2).

Start with a small installation. Model files, Python packages and caches may require several GB. Setup downloads weights from the model publishers and runs a sample through each requested model.

```sh
python -m pip install -r backend/requirements-ai.txt
python scripts/ai_setup.py eff dino face
```

Enable models in the same terminal before starting the service.

**Windows PowerShell**

```powershell
$env:SEQUOIA_AI = "eff,dino,face"
python scripts/start.py
```

**Linux or macOS**

```sh
export SEQUOIA_AI=eff,dino,face
python scripts/start.py
```

Open [the local workspace](http://127.0.0.1:8765) and run **Processing → Start analysis**. Click a photo for its model providers and scores. Select **Find similar** for up to 24 related frames. Use **Possible closed eyes** to inspect blink candidates. A failed optional module is listed on the photo. Correct the installation and restart before retrying. Unset SEQUOIA_AI and restart to return to basic analysis. Reanalyzing replaces stored signals for active frames.

## Full model set

Only install the additional quality dependencies if you want NIMA or MUSIQ. Install the models you intend to use. This example requests all six.

```sh
python -m pip install -r backend/requirements-iqa.txt
python scripts/ai_setup.py eff clip dino face nima musiq
```

Set `SEQUOIA_AI=eff,clip,dino,face,nima,musiq` using the shell syntax above. For smaller GPUs enable a subset or set `SEQUOIA_DEVICE=cpu` for PyTorch. The worker retains loaded models until restart. Start with one model if memory is limited.

| Key | Module and output | Interpretation |
| --- | --- | --- |
| eff | PyTorch EfficientNet-B0, ImageNet features | Visual features for preference learning and search. No wedding-specific training is assumed. |
| clip | OpenAI CLIP ViT-B/32, projected image features | Retrieves scenes with related content. |
| dino | Meta DINOv2 Small, class token | Captures visual structure across changes in framing. |
| face | MediaPipe Face Landmarker, up to 10 faces | A face is flagged when both blink coefficients reach 0.55. Peak smile and jaw movement may come from different faces. These signals do not establish a person's emotions or identity. |
| nima | PyIQA NIMA, AVA | Aesthetic estimate on a 1–10 scale. |
| musiq | PyIQA MUSIQ, KonIQ-10k | Technical quality estimate on an approximate 0–100 scale. |

### How the review score works

The starting value is the [technical estimate](design.md). When available, NIMA is mapped linearly to 0–100 and averaged with any MUSIQ score. The quality model average contributes 40% and the technical estimate 60%. A possible blink subtracts six points once per image. These are adjustable design choices in [ranking.py](../backend/app/core/ranking.py), without calibration on a wedding dataset.

For each pair, a regularized logistic model learns from the difference between the preferred and alternative feature vectors. Features include technical measurements, facial movement signals and available image embeddings. The model is refitted from the saved votes when groups are recomputed. Its contribution is bounded to ±18 points. Final scores are clipped to 0–100. Without votes the learned adjustment is zero. Comparisons with identical features cannot teach the model a distinction. Trashed frames do not participate until restored.

Each image embedding is normalized before concatenation and the result is normalized again. Only active photos with the same set of embedding models are compared. FAISS searches by inner product using a flat index below 2,000 candidates and approximate HNSW for 2,000 or more. NumPy provides an exact fallback. One index is cached in memory. Query results are cosine similarities, not probabilities. This search complements the existing hash groups. It does not accelerate the separate all-pairs hash comparison stage.

## ONNX Runtime and TensorRT

Export the EfficientNet feature network on the machine where you will run it.

```sh
python scripts/ai_setup.py eff --onnx
```

Export checks a fixed input against PyTorch with the ONNX Runtime CPU provider. Set `SEQUOIA_PROVIDER=cpu` before starting to use this artifact. The default is `torch`. For GPU inference, replace onnxruntime with onnxruntime-gpu in your environment, following the [provider compatibility guide](https://onnxruntime.ai/docs/execution-providers/TensorRT-ExecutionProvider.html). Install the matching CUDA, cuDNN and TensorRT libraries. Use `cuda` or `tensorrt` as the provider and run `python scripts/ai_setup.py eff --check`. TensorRT can delegate unsupported operations to CUDA or CPU. The displayed provider is the first registered session provider. The existing CUDA frame counter measures the original grayscale, Laplacian and histogram kernels separately.

## Tracking and privacy

Set `SEQUOIA_MLFLOW=1` before startup for optional MLflow runs under `SEQUOIA_DATA/mlruns`. Open that directory with a local MLflow UI using its absolute file URI as the backend store. Runs record enabled model names, requested provider, total frames, analysis failures, incomplete AI results, CUDA frame count and elapsed seconds. They exclude filenames, photos and embeddings. A logging failure is recorded in the server log and does not block the review.

Weights default to the models directory under project storage. Set `SEQUOIA_MODELS` to a private absolute directory consistently for setup and serving. PyIQA and framework caches may live separately. PyIQA can download missing weights during first use, including a check. Use trusted weights and review model and dataset licenses before commercial use. The project database holds embeddings, aggregate face signals and preferences locally. Deleting a project removes its records. Shared model caches and aggregate experiment logs remain.

## Codex skill users

Install the [updated ZIP](../website/downloads/sequoia.zip) and run the normal skill setup. Then ask local Codex to enable only the models you want.

> $sequoia Install the optional EfficientNet, DINOv2 and MediaPipe modules in the skill environment. Check them on CPU, start Sequoia with those modules enabled, and give me the local URL.

The installed skill includes the setup script and dependency lists. Its [operations guide](../skills/sequoia/references/operations.md) explains the paths. Model weights are downloaded separately.
