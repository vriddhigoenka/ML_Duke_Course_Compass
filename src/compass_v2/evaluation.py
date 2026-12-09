"""Explicit one-time new-test gate and family-level uncertainty estimates.

AI-generated. Training modules never call this module. It refuses to evaluate
unreviewed test data or a selection changed after sealing.
"""

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from src.evaluate import metrics
from . import DATA, CONFIG
from .ingestion import dump
from .ml import RankBundle, feature_rows, sha
from .retrieval import Index
from .schemas import GoalProfile


def validate_selection_plan(selection):
    """Bind the declared experiment and validation choice before any test access."""
    if selection.get("plan_sha256") != sha(CONFIG / "training_plan.json"):
        raise ValueError("Training plan changed since validation selection")
    configurations = selection.get("architecture_tuning", [])
    if not configurations or any(
        not np.isfinite([m["validation_ndcg"], m["validation_bce"]]).all()
        for m in configurations
    ):
        raise ValueError("Expected finite validation results for model selection")
    best = max(
        configurations,
        key=lambda m: (m["validation_ndcg"], -m["validation_bce"]),
    )
    if selection.get("selected") != best:
        raise ValueError("Selected model differs from the validation-only choice")
    if set(selection.get("development_hashes", {})) != {
        "relevance-train.json",
        "relevance-validation.json",
    }:
        raise ValueError("Both frozen development split hashes are required")


def seal_selection(run_dir):
    run = Path(run_dir)
    file = run / "selection.json"
    selection = json.loads(file.read_text())
    validate_selection_plan(selection)
    frozen = DATA / "benchmark/frozen/manifest.json"
    if not frozen.exists():
        raise ValueError("No independently reviewed frozen benchmark")
    if (run / "final-selection.seal.json").exists():
        raise ValueError("Selection already sealed; do not revise against test")
    index = Index()
    models = [
        *selection["architecture_tuning"],
        *selection["factorial_ablation"],
        *selection["optimizer_comparison"],
    ]
    if selection["corpus_sha256"] != index.report["corpus_sha256"]:
        raise ValueError("Corpus differs from model selection")
    for model in models:
        RankBundle(run / (model["id"] + ".npz"), model, selection["corpus_sha256"])
    manifest = json.loads(frozen.read_text())
    if any(
        selection["development_hashes"][key] != manifest["hashes"][key]
        for key in selection["development_hashes"]
    ):
        raise ValueError("Development labels differ from selection")
    if (
        sha(
            (
                Path(selection["skill_bundle"])
                if Path(selection["skill_bundle"]).is_absolute()
                else DATA.parents[1] / selection["skill_bundle"]
            )
            / "selection.json"
        )
        != selection["skill_selection_sha256"]
    ):
        raise ValueError("Skill bundle selection changed")
    seal = dict(
        selection_sha256=sha(file),
        benchmark_manifest_sha256=sha(frozen),
        corpus_sha256=selection["corpus_sha256"],
        plan_sha256=sha(CONFIG / "training_plan.json"),
        grouping_policy="Deduplicate exact opportunities; first five relevance tier core, others supporting; verified missing prerequisites go to unlock; no unknown-to-missing coercion.",
        threshold_policy="No calibrated ranking probabilities. Fixed model/feature/context settings from selection.",
        sealed_at=datetime.now(timezone.utc).isoformat(),
    )
    dump(run / "final-selection.seal.json", seal)
    return seal


def bootstrap_by_family(rows, seed=20261208, repetitions=1000):
    groups = {
        family: [r["ndcg"] for r in rows if r["family"] == family]
        for family in {r["family"] for r in rows}
    }
    if not groups:
        return None
    means = np.array([np.mean(v) for v in groups.values()])
    rng = np.random.default_rng(seed)
    samples = [
        float(rng.choice(means, len(means), replace=True).mean())
        for _ in range(repetitions)
    ]
    return dict(
        independent_units=len(means),
        resamples=repetitions,
        ndcg_mean=float(means.mean()),
        percentile_95=[float(x) for x in np.percentile(samples, [2.5, 97.5])],
        limitation="Uncertainty conditional on small incomplete reviewed pools; not proof of statistical superiority.",
    )


def final_test(run_dir):
    run = Path(run_dir)
    sealfile = run / "final-selection.seal.json"
    if not sealfile.exists():
        raise ValueError("Freeze model selection before opening final-test labels")
    seal = json.loads(sealfile.read_text())
    manifestfile = DATA / "benchmark/frozen/manifest.json"
    manifest = json.loads(manifestfile.read_text())
    if (
        sha(run / "selection.json") != seal["selection_sha256"]
        or sha(manifestfile) != seal["benchmark_manifest_sha256"]
        or sha(CONFIG / "training_plan.json") != seal["plan_sha256"]
    ):
        raise ValueError("Frozen selection/benchmark/plan changed")
    marker = DATA / "benchmark/frozen/final-test-accessed.json"
    if marker.exists():
        raise ValueError(
            "This benchmark test has already been opened. New decisions require a new untouched benchmark."
        )
    selection = json.loads((run / "selection.json").read_text())
    validate_selection_plan(selection)
    index = Index()
    if index.report["corpus_sha256"] != seal["corpus_sha256"]:
        raise ValueError("Corpus changed")
    # Dependency and bundle preflight never reads final-test labels.
    if index.model is None:
        raise ValueError(
            "Pinned semantic encoder/index required before final-test access"
        )
    skill_dir = Path(selection["skill_bundle"])
    if not skill_dir.is_absolute():
        skill_dir = DATA.parents[1] / skill_dir
    if sha(skill_dir / "selection.json") != selection["skill_selection_sha256"]:
        raise ValueError("Skill selection changed")
    for model in [
        *selection["architecture_tuning"],
        *selection["factorial_ablation"],
        *selection["optimizer_comparison"],
    ]:
        RankBundle(run / (model["id"] + ".npz"), model, seal["corpus_sha256"])
    feature_rows(
        GoalProfile(goal_text="Database systems and statistical inference"),
        index,
        skill_dir,
    )
    file = DATA / "benchmark/frozen/relevance-test.json"
    if sha(file) != manifest["hashes"][file.name]:
        raise ValueError("Test checksum mismatch")
    # Reserve the single test access before reading labels; failures remain recorded.
    marker.parent.mkdir(exist_ok=True, parents=True)
    with marker.open("x") as handle:
        json.dump(
            dict(
                run=str(run),
                selection_sha256=seal["selection_sha256"],
                started_at=datetime.now(timezone.utc).isoformat(),
            ),
            handle,
            indent=2,
        )
    test = json.loads(file.read_text())
    if not test.get("independent_test_reviewer") or test["review_counts"]["unreviewed"]:
        raise ValueError("All final-test pairs require actual independent human review")
    chosen = []
    for prefix in ["linear-pointwise", "mlp-pointwise", "mlp-pairwise"]:
        chosen.append(
            max(
                [
                    m
                    for m in selection["architecture_tuning"]
                    if m["id"].startswith(prefix)
                ],
                key=lambda m: (m["validation_ndcg"], -m["validation_bce"]),
            )
        )
    raw = []
    for method in [
        "lexical",
        "semantic",
        "hybrid",
        *chosen,
        *selection["factorial_ablation"],
        *selection["optimizer_comparison"],
    ]:
        name = method if isinstance(method, str) else method["id"]
        bundle = (
            None
            if isinstance(method, str)
            else RankBundle(
                run / (method["id"] + ".npz"), method, seal["corpus_sha256"]
            )
        )
        for query in test["queries"]:
            profile = GoalProfile(**query["profile"])
            if bundle is None:
                profile = profile.model_copy(update={"method": method})
                rows, _, actual, fallback = index.rank(profile, include_unmatched=True)
                if actual != method:
                    raise ValueError(
                        "Required semantic baseline unavailable; no silent test substitution"
                    )
            else:
                rows = feature_rows(
                    profile,
                    index,
                    selection["skill_bundle"],
                    False,
                    method["role_context"],
                    method["skill_features"],
                )
                scores = bundle.score([r["x"] for r in rows])
                order = sorted(
                    range(len(rows)),
                    key=lambda i: (-float(scores[i]), rows[i]["course"]["id"]),
                )
                rows = [rows[i] for i in order]
            ids = []
            course_ids = []
            seen = set()
            for row in rows:
                c = row["course"]
                if c["opportunity_id"] not in seen:
                    ids.append(c["opportunity_id"])
                    course_ids.append(c["id"])
                    seen.add(c["opportunity_id"])
            labels = [
                dict(
                    course_id=index.byid[j["course_id"]]["opportunity_id"],
                    grade=j["grade"],
                )
                for j in query["judgments"]
            ]
            relevant = {j["course_id"] for j in labels if j["grade"] >= 2}
            raw.append(
                dict(
                    method=name,
                    query_id=query["id"],
                    family=query["family_id"],
                    **metrics(ids[:5], labels),
                    candidate_recall_50=len(relevant & set(ids[:50]))
                    / max(1, len(relevant)),
                    top_opportunity_ids=ids[:50],
                    top_course_ids=course_ids[:50],
                    scope="Pre-academic grouping; exact-opportunity deduplication, same catalog/exclusions/pool. End-to-end grouping is covered by product traces and deterministic rule tests, not a human group-agreement claim.",
                )
            )
    summary = []
    for method in sorted({r["method"] for r in raw}):
        rows = [r for r in raw if r["method"] == method]
        summary.append(
            dict(
                method=method,
                n=len(rows),
                **{
                    m: float(np.mean([r[m] for r in rows]))
                    for m in ["precision", "recall", "ndcg", "candidate_recall_50"]
                },
                family_bootstrap=bootstrap_by_family(rows),
            )
        )
    result = dict(
        status="Actual one-time independent-reviewed test evaluation",
        summary=summary,
        raw=raw,
        selection_seal=seal,
        limitations=[
            "Catalog-fixed query generalization, not unseen catalog performance",
            "Recall relative to incomplete labeled pool",
            "Reviewer expertise is only what was actually supplied",
            "No student outcome or hiring claim",
            "No calibrated probabilities or hosted deployment claim",
        ],
    )
    dump(run / "final-test-results.json", result)
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["seal", "test"])
    p.add_argument("--run-dir", required=True)
    args = p.parse_args()
    result = (
        seal_selection(args.run_dir)
        if args.action == "seal"
        else final_test(args.run_dir)
    )
    print(json.dumps({k: v for k, v in result.items() if k != "raw"}, indent=2))


if __name__ == "__main__":
    main()
