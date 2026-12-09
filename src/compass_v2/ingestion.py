"""Explicit source registration and immutable snapshot ingestion; never runs legacy ingest.

AI-generated. Academic PDFs are evidence, never instructions. Development PDFs
are inventoried but excluded from the academic index and runtime database.
"""

import csv
import hashlib
import json
import logging
import re
import shutil
import sqlite3
from collections import Counter
from pathlib import Path
from pypdf import PdfReader
from . import ROOT, DATA, CONFIG, VERSION

logging.getLogger("pypdf").setLevel(logging.ERROR)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False))


def normalized(text):
    return re.sub(r"\s+", " ", text).strip()


def legacy_check():
    frozen = json.loads((DATA / "manifests/frozen_legacy.json").read_text())
    changed = [
        p
        for p, sha in frozen.items()
        if not (ROOT / p).exists() or digest(ROOT / p) != sha
    ]
    if changed:
        raise ValueError("Frozen legacy files changed: " + ", ".join(changed))
    return len(frozen)


def registry():
    proposed = json.loads((ROOT / "docs/rebuild/source_inventory.json").read_text())[
        "sources"
    ]
    result = []
    ids = [
        "cs-bs-current",
        "statistics-major",
        "mathematics-major",
        "project-instructions",
        "project-rubric",
    ]
    programs = ["CS", "STA", "MATH", None, None]
    urls = [
        "https://cs.duke.edu/undergraduate/degrees/BS",
        "https://stat.duke.edu/undergraduate/major",
        "https://math.duke.edu/undergraduate/major",
        None,
        None,
    ]
    prior_path = CONFIG / "source_registry.json"
    prior = (
        {s["document_id"]: s for s in json.loads(prior_path.read_text())}
        if prior_path.exists()
        else {}
    )
    for record, id, program, url in zip(proposed, ids, programs, urls):
        path = Path(record["file"])
        if not path.exists() and record["include_in_student_retrieval"]:
            snapshot = prior.get(id, {}).get("snapshot_path")
            if not snapshot:
                raise ValueError(
                    "Missing source and no packaged snapshot: " + str(path)
                )
            path = ROOT / snapshot
        if record["include_in_student_retrieval"] and (
            not path.exists() or digest(path) != record["sha256"]
        ):
            raise ValueError(
                "Supplied academic source changed/missing since inventory: " + str(path)
            )
        result.append(
            dict(
                document_id=id,
                path=str(path),
                kind=record["document_type"],
                program=program,
                degree=None,
                concentration=None,
                cohort_scope="Selected source-specific rules only; see rule applicability",
                source_url=url,
                retrieved_at="2026-12-08",
                sha256=record["sha256"],
                version=record["sha256"][:12],
                include_in_student_retrieval=record["include_in_student_retrieval"],
            )
        )
    for id, name, program, url in [
        ("ece-handbook", "20251015_ECEhandbook_F25_preF25.pdf", "ECE", None),
        (
            "cs-bs-original",
            "Bachelor of Science in Computer Science | Department of Computer Science.pdf",
            "CS",
            "https://cs.duke.edu/undergraduate/degrees/BS",
        ),
    ]:
        path = ROOT / "data/raw" / name
        result.append(
            dict(
                document_id=id,
                path=str(path),
                kind="degree_requirements",
                program=program,
                degree=None,
                concentration=None,
                cohort_scope="Historical supplied snapshot",
                source_url=url,
                retrieved_at="2026-12-04",
                sha256=digest(path),
                version=digest(path)[:12],
                include_in_student_retrieval=True,
            )
        )
    path = ROOT / "data/raw/courses-report.2026-12-04.csv"
    result.append(
        dict(
            document_id="course-catalog",
            path=str(path),
            kind="course_catalog",
            program=None,
            degree=None,
            concentration=None,
            cohort_scope="Catalog snapshot; no live offerings",
            source_url=None,
            retrieved_at="2026-12-04",
            sha256=digest(path),
            version=digest(path)[:12],
            include_in_student_retrieval=True,
        )
    )
    return result


def run():
    legacy_check()
    sources = registry()
    pages = []
    for source in sources:
        if not source["include_in_student_retrieval"]:
            continue
        path = Path(source["path"])
        target = (
            DATA / "sources" / source["document_id"] / source["version"] / path.name
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and digest(target) != source["sha256"]:
            raise ValueError("Archived snapshot differs: " + str(target))
        if not target.exists():
            shutil.copyfile(path, target)
        source["snapshot_path"] = str(target.relative_to(ROOT))
        if path.suffix.lower() == ".pdf":
            for number, page in enumerate(PdfReader(path).pages, 1):
                pages.append(
                    dict(
                        id=f"{source['document_id']}:{source['version']}:p{number}",
                        document_id=source["document_id"],
                        version=source["version"],
                        page=number,
                        filename=path.name,
                        text=page.extract_text() or "",
                        url=source["source_url"],
                    )
                )
    catalog = next(x for x in sources if x["kind"] == "course_catalog")
    courses = []
    audit = []
    with Path(catalog["path"]).open(encoding="utf-8-sig", newline="") as handle:
        for rownum, row in enumerate(csv.DictReader(handle), 2):
            subject = row["Subject code"].strip()
            number = row["Catalog Number"].strip()
            if subject not in {"COMPSCI", "ECE", "MATH", "STA", "EGR", "PHYSICS"}:
                continue
            code = f"{subject} {number}"
            title = row["Course Title"]
            description = row["Course Description"]
            reasons = []
            if subject not in {"COMPSCI", "ECE", "MATH", "STA"}:
                reasons.append("Supporting preparation subject")
            if number.endswith("L9"):
                reasons.append("Standalone lab-component suffix L9")
            if row["Grading Basis"] == "Transfer Grading Basis":
                reasons.append("Transfer-only record")
            if not description.strip() or description.strip() == "-":
                reasons.append("Missing course description")
            match = re.match(r"\d+", number)
            level = int(match.group()) if match else None
            id = f"course:{subject}:{number}"
            text = normalized(title + " " + description)
            opportunity = (
                "opportunity:" + hashlib.sha256(text.encode()).hexdigest()[:16]
            )
            source = dict(
                id=f"course-catalog:{catalog['version']}:r{rownum}",
                document_id="course-catalog",
                version=catalog["version"],
                filename=Path(catalog["path"]).name,
                row=rownum,
                excerpt=description,
            )
            courses.append(
                dict(
                    id=id,
                    legacy_id=f"csv-{rownum}",
                    code=code,
                    subject=subject,
                    number=number,
                    title=title,
                    description=description,
                    grading=row["Grading Basis"],
                    typical=row["Course Typically Offered"],
                    level=level,
                    graduate=level >= 500 if level is not None else None,
                    candidate=not reasons,
                    exclusion_reasons=reasons,
                    opportunity_id=opportunity,
                    opportunity_basis="Exact normalized title and description; display duplicate grouping only, never degree equivalence",
                    source=source,
                    credits=None,
                )
            )
            audit.append(
                dict(
                    course_id=id,
                    code=code,
                    eligible=not reasons,
                    reasons=reasons,
                    graduate=level >= 500 if level is not None else None,
                )
            )
    if len({c["id"] for c in courses}) != len(courses):
        raise ValueError("Duplicate exact course identity needs review")
    checksum = hashlib.sha256(json.dumps(courses, sort_keys=True).encode()).hexdigest()
    previous = DATA / "ingestion_report.json"
    if (
        previous.exists()
        and json.loads(previous.read_text())["corpus_sha256"] != checksum
    ):
        raise ValueError(
            "This versioned corpus is already prepared. Use a new namespace before changing its catalog; do not invalidate review packets in place."
        )
    groups = Counter(c["opportunity_id"] for c in courses)
    report = dict(
        version=VERSION,
        corpus_sha256=checksum,
        total_records=len(courses),
        recommendation_candidates=sum(c["candidate"] for c in courses),
        undergraduate_candidates=sum(
            c["candidate"] and not c["graduate"] for c in courses
        ),
        subjects=dict(Counter(c["subject"] for c in courses)),
        duplicate_text_groups=sum(n > 1 for n in groups.values()),
        duplicate_policy="Exact full normalized title/description only; no global code aliases",
        unknowns=[
            "Live course offerings",
            "Credits",
            "All-course prerequisite coverage",
            "Complete degree audit",
            "Catalog suffix to department-page equivalence",
        ],
        eligibility=audit,
    )
    for name, value in [
        ("registry.json", sources),
        ("pages.json", pages),
        ("courses.json", courses),
        ("ingestion_report.json", report),
    ]:
        dump(DATA / name, value)
    dump(CONFIG / "source_registry.json", sources)
    taxonomy = json.loads((ROOT / "docs/rebuild/career_taxonomy.json").read_text())
    dump(CONFIG / "career_taxonomy.json", taxonomy)
    db = sqlite3.connect(DATA / "catalog.sqlite3")
    with db:
        for name, rows in [("courses", courses), ("pages", pages)]:
            db.execute(
                f"CREATE TABLE IF NOT EXISTS {name} (id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )
            db.executemany(
                f"INSERT OR REPLACE INTO {name}(id,payload) VALUES (?,?)",
                [(x["id"], json.dumps(x)) for x in rows],
            )
        db.execute(
            "CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY,payload TEXT NOT NULL)"
        )
        db.execute(
            "INSERT OR REPLACE INTO metadata VALUES (?,?)",
            ("ingestion", json.dumps(report)),
        )
    db.close()
    legacy_check()
    print(json.dumps({k: v for k, v in report.items() if k != "eligibility"}, indent=2))


if __name__ == "__main__":
    run()
