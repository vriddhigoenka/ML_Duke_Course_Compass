"""Prepare a local archive from an explicit allowlist; never uploads. AI-generated."""

from pathlib import Path
import argparse
import hashlib
import json
import zipfile
from src.ingest import ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--goal-first", action="store_true")
    args = parser.parse_args()
    output = ROOT / "output"
    output.mkdir(exist_ok=True)
    files = []
    for name in [
        "README.md",
        "SETUP.md",
        "ATTRIBUTION.md",
        "requirements.txt",
        "requirements-dev.txt",
        ".env.example",
        ".gitignore",
        "Dockerfile",
        ".dockerignore",
    ]:
        files.append(ROOT / name)
    for folder in ["src", "tests", "notebooks", "videos", "deploy"]:
        files.extend(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
        )
    files.extend(
        p
        for p in (ROOT / "docs").rglob("*")
        if p.is_file() and "references" not in p.parts
    )
    for folder in [
        "data/raw",
        "data/evaluation",
        "data/reranker",
        "models/reranker",
        "models/lecture_baseline",
    ]:
        files.extend(
            p
            for p in (ROOT / folder).rglob("*")
            if p.is_file() and ".matplotlib" not in p.parts
        )
    files.extend(
        ROOT / "data/processed" / name
        for name in [
            "courses.json",
            "rules.json",
            "document_chunks.json",
            "manifest.json",
        ]
    )
    files.extend(
        ROOT / "models" / name for name in ["README.md", "model_manifest.json"]
    )
    if args.goal_first:
        files.append(ROOT / "requirements-v2.txt")
        # The rebuild verifies these exact legacy artifacts at startup, including
        # the archived source QA files omitted from the smaller original ZIP.
        frozen = json.loads((ROOT / "data/v3/manifests/frozen_legacy.json").read_text())
        files.extend(ROOT / name for name in frozen)
        for folder in [
            "config/v2",
            "data/v3",
            "models/v3",
            "config/v4",
            "data/v4",
            "models/v4",
        ]:
            files.extend(
                p
                for p in (ROOT / folder).rglob("*")
                if p.is_file()
                and "reviews" not in p.relative_to(ROOT / folder).parts
                and "frozen" not in p.relative_to(ROOT / folder).parts
                and not p.name.startswith("runtime.sqlite3")
                and not p.name.endswith(("-journal", "-wal", "-shm"))
            )
    selected = sorted(set(files))
    assert all(p.exists() for p in selected)
    assert not any(
        p.name == ".env" or ".venv" in p.parts or "hf-cache" in p.parts
        for p in selected
    )
    archive = output / (
        "duke-course-compass-goal-first.zip"
        if args.goal_first
        else "duke-course-compass-submission.zip"
    )
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in selected:
            z.write(p, Path("duke-course-compass") / p.relative_to(ROOT))
    manifest = dict(
        files=len(selected),
        archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        bytes=archive.stat().st_size,
        scope="Local archive only; no public repository/deployment/submission. Includes user-provided raw course sources; review redistribution rights before public upload.",
        excluded=[
            "virtual environment",
            "credentials",
            "large downloaded MiniLM weights/cache",
            "private course handout/template references",
            "temporary QA/reproduction files",
        ],
        model_setup="Run src.setup_model once after installation; legacy trained reranker weights are included. No rebuild ranker is trained or active.",
        edition="goal-first with preserved legacy" if args.goal_first else "legacy",
    )
    (
        output
        / (
            "goal_first_package_manifest.json"
            if args.goal_first
            else "package_manifest.json"
        )
    ).write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
