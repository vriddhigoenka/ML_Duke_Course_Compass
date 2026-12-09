"""Annotation import and freeze gates. AI-generated; never invents reviewer decisions."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from . import ROOT, DATA
from .ingestion import dump

BENCH = DATA / "benchmark"
REVIEWS = DATA / "reviews"


def packet(task, split):
    if task not in ["relevance", "skills"] or split not in [
        "train",
        "validation",
        "test",
    ]:
        raise ValueError("Unknown annotation task or split")
    path = BENCH / f"{'skills-' if task == 'skills' else ''}{split}.packet.json"
    manifest = json.loads((BENCH / "manifest.json").read_text())
    if (
        hashlib.sha256(path.read_bytes()).hexdigest()
        != manifest["packet_hashes"][path.name]
    ):
        raise ValueError(
            "Prepared annotation packet checksum changed; version a new packet"
        )
    return json.loads(path.read_text())


def import_review(submission):
    task = submission.get("task")
    split = submission.get("split")
    original = packet(task, split)
    reviewer = submission.get("reviewer")
    if not isinstance(reviewer, dict) or not str(reviewer.get("name", "")).strip():
        raise ValueError("Actual reviewer name is required; do not invent one")
    if submission.get("corpus_sha256") != original["corpus_sha256"]:
        raise ValueError("Review corpus does not match prepared packet")
    expected = (
        {q["id"]: q for q in original.get("queries", [])}
        if task == "relevance"
        else {c["course_id"]: c for c in original["courses"]}
    )
    submitted = (
        submission.get("queries", [])
        if task == "relevance"
        else submission.get("courses", [])
    )
    key = "id" if task == "relevance" else "course_id"
    if (
        len(submitted) != len(expected)
        or len({r[key] for r in submitted}) != len(submitted)
        or {r[key] for r in submitted} != set(expected)
    ):
        raise ValueError(
            "Review must preserve every prepared identity; use null for unreviewed labels"
        )
    imported = json.loads(json.dumps(original))
    counts = dict(reviewed=0, unreviewed=0)
    target = {
        r[key]: r for r in imported["queries" if task == "relevance" else "courses"]
    }
    for row in submitted:
        id = row[key]
        source = expected[id]
        if task == "relevance":
            labels = row.get("judgments", [])
            allowed = {j["course_id"] for j in source["judgments"]}
            if (
                len(labels) != len(allowed)
                or len({j["course_id"] for j in labels}) != len(labels)
                or {j["course_id"] for j in labels} != allowed
            ):
                raise ValueError(
                    "Course judgments must preserve the prepared pool exactly"
                )
            mapping = {j["course_id"]: j for j in target[id]["judgments"]}
            for label in labels:
                grade = label.get("grade")
                if grade is not None and (
                    type(grade) is not int or grade not in [0, 1, 2, 3]
                ):
                    raise ValueError(
                        "Relevance grades are null or integers zero through three"
                    )
                mapping[label["course_id"]]["grade"] = grade
                mapping[label["course_id"]]["reviewer_comment"] = str(
                    label.get("reviewer_comment", "")
                )[:2000]
                counts["unreviewed" if grade is None else "reviewed"] += 1
        else:
            if set(row.get("labels", {})) != set(source["labels"]):
                raise ValueError("Skill vocabulary mismatch")
            for skill, value in row["labels"].items():
                if value is not None and (
                    type(value) is not int or value not in [0, 1]
                ):
                    raise ValueError(
                        "Skill labels are null, zero or one; unknown is not a negative"
                    )
                target[id]["labels"][skill] = value
                counts["unreviewed" if value is None else "reviewed"] += 1
    if split == "test" and (
        not submission.get("independent_test_reviewer") or counts["unreviewed"]
    ):
        raise ValueError(
            "Test sealing requires independent-review attestation and every test judgment reviewed"
        )
    imported.update(
        reviewer=reviewer,
        independent_test_reviewer=bool(submission.get("independent_test_reviewer")),
        review_counts=counts,
        reviewed_at=datetime.now(timezone.utc).isoformat(),
        family_grouping_reviewed=bool(submission.get("family_grouping_reviewed")),
        source_packet_sha256=hashlib.sha256(
            json.dumps(original, sort_keys=True).encode()
        ).hexdigest(),
    )
    fingerprint = hashlib.sha256(
        json.dumps(imported, sort_keys=True).encode()
    ).hexdigest()
    path = REVIEWS / f"{task}-{split}-{fingerprint[:16]}.json"
    dump(path, imported)
    dump(
        REVIEWS / f"{task}-{split}.pointer.json",
        dict(
            path=str(path.relative_to(ROOT)),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            counts=counts,
        ),
    )
    return dict(
        status="review-imported",
        task=task,
        split=split,
        counts=counts,
        review_path=str(path.relative_to(ROOT)),
        test_evaluated=False,
    )


def reviewed(task, split):
    pointer = REVIEWS / f"{task}-{split}.pointer.json"
    if not pointer.exists():
        raise ValueError(
            f"Missing actual {task} {split} review. Prepare/review/import the packet first."
        )
    info = json.loads(pointer.read_text())
    path = ROOT / info["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != info["sha256"]:
        raise ValueError("Reviewed file checksum mismatch")
    return json.loads(path.read_text()), info


def freeze():
    folder = BENCH / "frozen"
    if folder.exists():
        raise ValueError(
            "A reviewed benchmark is already frozen; version a new benchmark instead"
        )
    # Explicit freeze is the only place that binds sealed test review hashes.
    records = []
    for task in ["relevance", "skills"]:
        for split in ["train", "validation", "test"]:
            data, info = reviewed(task, split)
            if not data["review_counts"]["reviewed"]:
                raise ValueError("No actual reviewed labels in " + task + " " + split)
            if task == "relevance" and not data.get("family_grouping_reviewed"):
                raise ValueError(
                    "Actual intent-family/near-duplicate review must be attested before freezing"
                )
            if split == "test" and (
                not data["independent_test_reviewer"]
                or data["review_counts"]["unreviewed"]
            ):
                raise ValueError("Independent complete test review required")
            records.append((task, split, data))
    folder.mkdir()
    hashes = {}
    for task, split, data in records:
        path = folder / f"{task}-{split}.json"
        dump(path, data)
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = dict(
        status="Reviewed benchmark frozen; no final evaluation yet",
        hashes=hashes,
        corpus_sha256=records[0][2]["corpus_sha256"],
        test_evaluation_locked=True,
        selection_frozen=False,
        review_provenance="See each immutable reviewed source; no claim of expert review unless the actual reviewer identifies that role.",
    )
    dump(folder / "manifest.json", manifest)
    return manifest


def status():
    result = {}
    for task in ["relevance", "skills"]:
        for split in ["train", "validation", "test"]:
            try:
                data, info = reviewed(task, split)
                result[task + "-" + split] = dict(
                    counts=info["counts"],
                    independent_attestation=data["independent_test_reviewer"],
                )
            except ValueError:
                result[task + "-" + split] = {"status": "Awaiting actual review"}
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["import", "freeze", "status"])
    p.add_argument("path", nargs="?")
    args = p.parse_args()
    if args.action == "import":
        print(
            json.dumps(import_review(json.loads(Path(args.path).read_text())), indent=2)
        )
    elif args.action == "freeze":
        print(json.dumps(freeze(), indent=2))
    else:
        print(json.dumps(status(), indent=2))


if __name__ == "__main__":
    main()
