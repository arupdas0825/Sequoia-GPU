"""Package the local agent skill after npm ci and npm run build in frontend."""

import hashlib
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "website/downloads/sequoia.zip"
SKILL = ROOT / "skills/sequoia"
LIBS = (
    "react",
    "react-dom",
    "scheduler",
    "react-router",
    "react-router-dom",
    "lucide-react",
    "cookie",
    "set-cookie-parser",
)


def payload():
    for name in (
        "SKILL.md",
        "agents/openai.yaml",
        "references/operations.md",
        "scripts/sequoia.py",
    ):
        yield name, (SKILL / name).read_bytes()
    for pattern in (
        "LICENSE",
        "scripts/start.py",
        "scripts/ai_setup.py",
        "backend/requirements-ai.txt",
        "backend/requirements-iqa.txt",
        "backend/requirements.txt",
        "backend/app/**/*.py",
        "cuda-engine/CMakeLists.txt",
        "cuda-engine/include/*.hpp",
        "cuda-engine/kernels/*.cu",
        "cuda-engine/src/*.cu",
        "frontend/dist/index.html",
        "frontend/dist/logo.jpeg",
    ):
        paths = sorted(ROOT.glob(pattern))
        if not paths:
            raise FileNotFoundError(pattern)
        for file in paths:
            yield "runtime/" + file.relative_to(ROOT).as_posix(), file.read_bytes()
    entry = (ROOT / "frontend/dist/index.html").read_text(encoding="utf-8")
    assets = re.findall(r'"/(assets/[\w.-]+\.(?:js|css))"', entry)
    if not assets:
        raise ValueError("Rebuild frontend/dist first")
    for asset in sorted(set(assets)):
        yield (
            "runtime/frontend/dist/" + asset,
            (ROOT / "frontend/dist" / asset).read_bytes(),
        )
    for lib in LIBS:
        license_file = next((ROOT / "frontend/node_modules" / lib).glob("LICENSE*"))
        yield "runtime/licenses/" + lib + ".txt", license_file.read_bytes()


def main():
    files = dict(payload())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(OUTPUT, "w") as archive:
        for name, content in sorted(files.items()):
            entry = ZipInfo("sequoia/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(
                entry, content, compress_type=ZIP_DEFLATED, compresslevel=9
            )
    digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    OUTPUT.with_suffix(".zip.sha256").write_text(
        f"{digest}  {OUTPUT.name}\n", encoding="ascii"
    )
    print(f"{OUTPUT.name} ({len(files)} files) {digest}")


if __name__ == "__main__":
    main()
