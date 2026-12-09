"""Explicit promotion of a previously sealed, actually evaluated new model bundle.

AI-generated. No active file is created until real review/training/test gates pass.
Historical models are incompatible and are never candidates for this registry.
"""

import argparse
import json
from pathlib import Path
from . import ROOT
from .ingestion import dump
from .ml import RankBundle, feature_rows, sha

ACTIVE = ROOT / "models/v3/active.json"


def resolve(path):
    path = Path(path)
    return path if path.is_absolute() else ROOT / path


class ActiveModel:
    def __init__(self, index, record):
        self.index = index
        self.run = resolve(record["run_dir"])
        selection = json.loads((self.run / "selection.json").read_text())
        if (
            sha(self.run / "selection.json") != record["selection_sha256"]
            or sha(self.run / "final-test-results.json") != record["test_report_sha256"]
        ):
            raise ValueError("Active model selection/test report changed")
        if selection["corpus_sha256"] != index.report["corpus_sha256"]:
            raise ValueError("Active model corpus does not match this catalog")
        self.metadata = selection["selected"]
        self.skill_dir = resolve(selection["skill_bundle"])
        if (
            sha(self.skill_dir / "selection.json")
            != selection["skill_selection_sha256"]
        ):
            raise ValueError("Active skill model metadata changed")
        self.model = RankBundle(
            self.run / (self.metadata["id"] + ".npz"),
            self.metadata,
            index.report["corpus_sha256"],
        )
        self.skill_meta = json.loads((self.skill_dir / "selection.json").read_text())

    def rank(self, profile):
        rows = feature_rows(
            profile.model_copy(update={"method": "hybrid"}),
            self.index,
            self.skill_dir,
            False,
            self.metadata["role_context"],
            self.metadata["skill_features"],
        )
        if not rows:
            return []
        scores = self.model.score([r["x"] for r in rows])
        for i, row in enumerate(rows):
            row["score"] = float(scores[i])
        return sorted(rows, key=lambda r: (-r["score"], r["course"]["id"]))


def load_active(index):
    from .quality import ACTIVE as QUALITY_ACTIVE, QualityModel

    if QUALITY_ACTIVE.exists():
        if ACTIVE.exists():
            return (
                None,
                "Two active model registries exist; explicitly keep one selection.",
            )
        try:
            return QualityModel(index, json.loads(QUALITY_ACTIVE.read_text())), None
        except (ValueError, KeyError, OSError) as error:
            return None, str(error)[:250]
    if not ACTIVE.exists():
        return None, None
    if index.model is None:
        return (
            None,
            "Pinned semantic encoder is unavailable; learned mode cannot use substituted features.",
        )
    try:
        return ActiveModel(index, json.loads(ACTIVE.read_text())), None
    except (ValueError, KeyError, OSError) as e:
        return None, str(e)[:250]


def activate(run_dir):
    run = Path(run_dir).resolve()
    if not run.is_relative_to(ROOT):
        raise ValueError(
            "Store versioned release models inside the project for portable paths"
        )
    report_path = run / "final-test-results.json"
    seal_path = run / "final-selection.seal.json"
    if not report_path.exists() or not seal_path.exists():
        raise ValueError(
            "Promotion requires actual sealed, independently reviewed final-test results"
        )
    seal = json.loads(seal_path.read_text())
    report = json.loads(report_path.read_text())
    if (
        sha(run / "selection.json") != seal["selection_sha256"]
        or report.get("status")
        != "Actual one-time independent-reviewed test evaluation"
        or report.get("selection_seal") != seal
    ):
        raise ValueError("Invalid or changed final selection/report")
    selection = json.loads((run / "selection.json").read_text())
    selected = selection["selected"]["id"]
    if selected not in {r["method"] for r in report["summary"]}:
        raise ValueError("Preselected model was not included in the final test")
    record = dict(
        run_dir=str(run.relative_to(ROOT)),
        selection_sha256=sha(run / "selection.json"),
        test_report_sha256=sha(report_path),
        selected_id=selected,
        promotion="Previously validation-selected model; never choose a different architecture using final-test scores",
    )
    from .retrieval import Index

    index = Index()
    if index.model is None:
        raise ValueError("Pinned semantic encoder/index required before promotion")
    ActiveModel(index, record)
    if ACTIVE.exists():
        history = ROOT / "models/v3/promotions"
        history.mkdir(exist_ok=True)
        (history / (sha(ACTIVE)[:16] + ".json")).write_bytes(ACTIVE.read_bytes())
    dump(ACTIVE, record)
    return record


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-dir", required=True)
    args = p.parse_args()
    print(json.dumps(activate(args.run_dir), indent=2))


if __name__ == "__main__":
    main()
