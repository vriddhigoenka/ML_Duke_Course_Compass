"""AI-generated reviewed-ranking improvement protocol; see ATTRIBUTION.md.

Historical data/models are read-only. Unknown grades are never negative targets.
This smaller protocol needs relevance judgments only, not a skill-label dataset.
"""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import time
import zipfile

import numpy as np

from . import ROOT
from .ingestion import dump, legacy_check
from .retrieval import Index, MODEL_ID, MODEL_REVISION, encoder_checksum
from .schemas import GoalProfile
from .ml import FEATURES, RankBundle, export_rank, fit_rank, sha
from src.evaluate import metrics

DATA = Path(os.getenv("COMPASS_QUALITY_DATA", ROOT / "data/v4"))
PLAN_FILE = Path(os.getenv("COMPASS_QUALITY_PLAN", ROOT / "config/v4/plan.json"))
ACTIVE = ROOT / "models/v4/active.json"


def plan():
    return json.loads(PLAN_FILE.read_text())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def canonical_rows(rows):
    seen = set()
    out = []
    for row in rows:
        key = row["course"]["opportunity_id"]
        if key not in seen:
            seen.add(key)
            out.append(row)
    return out


def baseline(index, profile, method, career=False, industry=False):
    # Removing optional context gives true goal-only baselines. Same candidates.
    p = profile.model_copy(
        update=dict(
            method=method,
            career_category_id=profile.career_category_id if career else None,
            role_id=profile.role_id if career else None,
            industry_id=profile.industry_id if industry else None,
        )
    )
    rows, _, actual, _ = index.rank(p, include_unmatched=True)
    if actual != method:
        raise ValueError("Required baseline unavailable; no silent substitution")
    return canonical_rows(rows)


def prepare():
    legacy_check()
    p = plan()
    index = Index()
    if index.model is None:
        raise ValueError("Pinned MiniLM/index required before pooling baselines")
    if (DATA / "manifest.json").exists():
        raise ValueError(
            "Packet already prepared. Preserve it; use a new COMPASS_QUALITY_DATA and plan for revisions."
        )
    queries = []
    rng = random.Random(p["seed"])
    for scenario in p["scenarios"]:
        profile = GoalProfile(
            goal_type="build-a-project",
            **{k: v for k, v in scenario.items() if k not in ["family_id", "split"]},
        )
        rankings = [
            baseline(index, profile, m) for m in ["lexical", "semantic", "hybrid"]
        ]
        rankings += [
            baseline(index, profile, "hybrid", True, False),
            baseline(index, profile, "hybrid", False, True),
            baseline(index, profile, "hybrid", True, True),
        ]
        pooled = []
        seen = set()
        for rank in range(len(index.pool)):
            for ranking in rankings:
                if rank < len(ranking):
                    c = ranking[rank]["course"]
                    if c["opportunity_id"] not in seen:
                        seen.add(c["opportunity_id"])
                        pooled.append(c)
            if len(pooled) >= p["pool_size"] - 2:
                break
        pooled = pooled[: p["pool_size"] - 2]
        remaining = [
            r["course"]
            for r in rankings[0]
            if r["course"]["opportunity_id"]
            not in {c["opportunity_id"] for c in pooled}
        ]
        pooled += rng.sample(remaining, 2)
        rng.shuffle(pooled)
        judgments = [
            dict(
                course_id=c["id"],
                opportunity_id=c["opportunity_id"],
                code=c["code"],
                title=c["title"],
                description=c["description"],
                source=c["source"],
                grade=None,
                comment="",
            )
            for c in pooled
        ]
        queries.append(
            dict(
                id="quality-" + scenario["family_id"],
                family_id=scenario["family_id"],
                split=scenario["split"],
                profile=profile.model_dump(),
                judgments=judgments,
            )
        )
    embeddings = index.model.encode(
        [q["profile"]["goal_text"] for q in queries],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    flags = []
    for i, a in enumerate(queries):
        for j, b in enumerate(queries[:i]):
            similarity = float(embeddings[i] @ embeddings[j])
            if a["split"] != b["split"] and similarity >= 0.68:
                flags.append(
                    dict(
                        id=a["id"] + "|" + b["id"],
                        a=a["id"],
                        b=b["id"],
                        similarity=similarity,
                        related=None,
                    )
                )
    grouping = dict(
        goals=[
            dict(
                id=q["id"],
                family_id=q["family_id"],
                split=q["split"],
                goal=q["profile"]["goal_text"],
            )
            for q in queries
        ],
        cross_split_similarity_flags=flags,
        policy="Similarity is a screening aid, not proof of independence. Inspect all intents; related families must move together in a new version before training.",
    )
    dump(DATA / "family-review.json", grouping)
    hashes = {}
    for split in ["train", "validation", "test"]:
        packet = dict(
            task="relevance",
            split=split,
            corpus_sha256=index.report["corpus_sha256"],
            queries=[q for q in queries if q["split"] == split],
            family_review=grouping,
            label_provenance="AI-authored goals; actual catalog candidates; every grade unknown until a named human supplies it.",
        )
        path = DATA / (split + ".packet.json")
        dump(path, packet)
        hashes[path.name] = sha(path)
    manifest = dict(
        protocol="reviewed-ranking-v4",
        status="Ungraded; no new model trained",
        plan_sha256=sha(PLAN_FILE),
        corpus_sha256=index.report["corpus_sha256"],
        encoder=MODEL_ID,
        encoder_revision=MODEL_REVISION,
        encoder_weights_sha256=encoder_checksum(),
        packet_hashes=hashes,
        query_count=len(queries),
        judgment_count=sum(len(q["judgments"]) for q in queries),
        family_review_sha256=sha(DATA / "family-review.json"),
        pool="Six round-robin lexical/semantic/RRF/context candidates plus two random catalog candidates; shuffled. No generated grades.",
        test_opened=False,
    )
    dump(DATA / "manifest.json", manifest)
    review_pages()
    return manifest


def packet(split):
    if split not in ["train", "validation", "test"]:
        raise ValueError("Unknown review split")
    manifest = json.loads((DATA / "manifest.json").read_text())
    path = DATA / (split + ".packet.json")
    if sha(path) != manifest["packet_hashes"][path.name]:
        raise ValueError("Prepared packet changed")
    return json.loads(path.read_text())


def import_review(path):
    value = json.loads(Path(path).read_text())
    split = value.get("split")
    original = packet(split)
    if value.get("packet_sha256") != sha(DATA / (split + ".packet.json")):
        raise ValueError("Review belongs to another packet")
    if not isinstance(value.get("reviewer"), str) or not value["reviewer"].strip():
        raise ValueError("Actual reviewer name required")
    required = {
        x["id"] for x in original["family_review"]["cross_split_similarity_flags"]
    }
    answers = value.get("family_answers", {})
    if not set(answers) <= required or any(
        type(v) is not bool for v in answers.values()
    ):
        raise ValueError("Invalid family review response")
    if split == "test" and not value.get("independent_reviewer"):
        raise ValueError("Independent final-test reviewer required")
    expected = {q["id"]: q for q in original["queries"]}
    submitted = value.get("queries", [])
    if len(submitted) != len(expected) or {q["id"] for q in submitted} != set(expected):
        raise ValueError("Review must preserve every goal")
    reviewed = copy.deepcopy(original)
    targets = {q["id"]: q for q in reviewed["queries"]}
    known = 0
    for q in submitted:
        labels = q["judgments"]
        allowed = {j["course_id"] for j in expected[q["id"]]["judgments"]}
        if len(labels) != len(allowed) or {j["course_id"] for j in labels} != allowed:
            raise ValueError(
                "Preserve the exact candidate pool; leave uncertainty null"
            )
        mapping = {j["course_id"]: j for j in targets[q["id"]]["judgments"]}
        for label in labels:
            grade = label.get("grade")
            if grade is not None and (type(grade) is not int or grade not in range(4)):
                raise ValueError("Grades are null or integers 0 through 3")
            mapping[label["course_id"]]["grade"] = grade
            mapping[label["course_id"]]["comment"] = str(label.get("comment", ""))[
                :2000
            ]
            known += grade is not None
    total = sum(len(q["judgments"]) for q in original["queries"])
    if split == "test" and known != total:
        raise ValueError("All final-test judgments require review")
    reviewed["label_provenance"] = (
        "Actual named human review; unknowns remain null. See reviewer and comments."
    )
    reviewed.update(
        reviewer=value["reviewer"],
        independent_reviewer=bool(value.get("independent_reviewer")),
        family_grouping_reviewed=bool(value.get("family_grouping_reviewed")),
        family_answers=answers,
        known=known,
        total=total,
    )
    target = DATA / "reviews" / (split + "-" + digest(reviewed)[:16] + ".json")
    dump(target, reviewed)
    dump(
        DATA / "reviews" / (split + ".pointer.json"),
        dict(path=str(target.resolve()), sha256=sha(target)),
    )
    return dict(split=split, reviewed=known, unknown=total - known)


def reviewed(split):
    pointer = DATA / "reviews" / (split + ".pointer.json")
    if not pointer.exists():
        raise ValueError(
            "Missing actual human "
            + split
            + " relevance review; no supervised training has started"
        )
    info = json.loads(pointer.read_text())
    path = Path(info["path"])
    if sha(path) != info["sha256"]:
        raise ValueError("Reviewed data changed")
    return json.loads(path.read_text())


def freeze():
    if (DATA / "frozen").exists():
        raise ValueError("Already frozen; use a new version")
    rows = [reviewed(s) for s in ["train", "validation"]]
    p = plan()
    if json.loads((DATA / "manifest.json").read_text())["plan_sha256"] != sha(
        PLAN_FILE
    ):
        raise ValueError("Prepared plan changed; create a new version before review")
    for data in rows:
        validate_family_review(data)
        if data["known"] != data["total"]:
            raise ValueError(
                "This small benchmark needs complete pools; unknowns remain unknown and block freeze"
            )
        if any(
            not any(j["grade"] >= 2 for j in q["judgments"]) for q in data["queries"]
        ):
            raise ValueError(
                "A pool has no relevant course. Report inadequate coverage and version a new pool; never invent a positive label."
            )
    labels = [j["grade"] for q in rows[0]["queries"] for j in q["judgments"]]
    if (
        len(labels) < p["minimum_train_pairs"]
        or len({q["family_id"] for q in rows[0]["queries"]})
        < p["minimum_train_families"]
        or sum(g >= 2 for g in labels) < p["minimum_positive"]
        or sum(g <= 1 for g in labels) < p["minimum_negative"]
    ):
        raise ValueError("Insufficient reviewed training support")
    if (
        len({q["family_id"] for q in rows[1]["queries"]})
        < p["minimum_validation_families"]
    ):
        raise ValueError("Insufficient independent validation families")
    families = [
        {q["family_id"] for q in data["queries"]} for data in [*rows, packet("test")]
    ]
    if any(families[i] & families[j] for i in range(3) for j in range(i)):
        raise ValueError("Intent-family leakage")
    hashes = {}
    for data in rows:
        path = DATA / "frozen" / (data["split"] + ".json")
        dump(path, data)
        hashes[path.name] = sha(path)
    dump(
        DATA / "frozen/manifest.json",
        dict(
            hashes=hashes,
            prepared_manifest_sha256=sha(DATA / "manifest.json"),
            plan_sha256=sha(PLAN_FILE),
            status="Actual reviewed development data frozen; final test remains separate",
        ),
    )
    return dict(status="frozen", counts=[len(x["queries"]) for x in rows])


def validate_family_review(data):
    required = {f["id"] for f in data["family_review"]["cross_split_similarity_flags"]}
    if (
        not data.get("family_grouping_reviewed")
        or set(data.get("family_answers", {})) != required
    ):
        raise ValueError(
            "Inspect all families and resolve every cross-split overlap flag before freezing"
        )
    if any(data["family_answers"].values()):
        raise ValueError(
            "Related intents cross splits; regroup in a NEW version before training"
        )


def development():
    path = DATA / "frozen/manifest.json"
    if not path.exists():
        raise ValueError(
            "Actual reviewed benchmark not frozen; supervised training is blocked"
        )
    manifest = json.loads(path.read_text())
    if manifest["prepared_manifest_sha256"] != sha(DATA / "manifest.json"):
        raise ValueError("Prepared benchmark identity changed")
    out = []
    for split in ["train", "validation"]:
        file = DATA / "frozen" / (split + ".json")
        if sha(file) != manifest["hashes"][file.name]:
            raise ValueError("Frozen development data changed")
        out.append(json.loads(file.read_text()))
    return *out, manifest


def review_pages():
    """Offline, blinded pages: no suggested AI grades or model scores shown."""
    out = ROOT / "output/quality-review"
    out.mkdir(parents=True, exist_ok=True)
    template = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Course relevance review</title>
<style>body{font:16px Arial,sans-serif;max-width:1000px;margin:32px auto;padding:0 20px;color:#17243b}h1,h2{color:#012169}label,select,textarea,input{display:block;margin:8px 0}select,input,textarea,button{font:inherit;padding:8px}article{border:1px solid #bbc9df;padding:16px;margin:12px 0}small{color:#53627a}button{margin:12px 8px 12px 0}summary{cursor:pointer}table{border-collapse:collapse}td,th{padding:8px;border:1px solid #ccd4df;vertical-align:top}.check input{display:inline}#status{padding:12px;background:#edf3fc}</style>
<h1>Review course relevance</h1><p>Judge whether the catalog teaches the stated learning goal. Career and industry are secondary context. Ignore prerequisites and degree eligibility here. 3 = directly useful, 2 = supporting, 1 = tangential, 0 = irrelevant. Leave uncertain judgments unknown and add a comment.</p>
<p id="status"></p><label>Your actual name<input id="reviewer"></label><label class="check"><input type="checkbox" id="independent"> I am an independent test reviewer who did not train or select the models.</label>
<details><summary>Inspect all intent families and cross-split similarity flags</summary><div id="families"></div><div id="flags"></div></details>
<label class="check"><input type="checkbox" id="family"> I inspected all goal families and resolved potential overlap. If related intents cross splits, I will report that rather than attest to independence.</label>
<label>Goal<select id="goal"></select></label><h2 id="title"></h2><p id="context"></p><div id="rows"></div><button id="previous">Previous goal</button><button id="next">Next goal</button><button id="download">Download reviewed JSON</button>
<script>const PACKET=__PACKET__,HASH=__HASH__;const $=id=>document.getElementById(id),el=(tag,text)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;return x};let data=structuredClone(PACKET),answers={},pos=0;const KEY='duke-quality-review-'+HASH;try{const d=JSON.parse(localStorage.getItem(KEY)||'null');if(d){data=d.data;answers=d.answers;$('reviewer').value=d.reviewer||''}}catch{}function save(){localStorage.setItem(KEY,JSON.stringify({data,answers,reviewer:$('reviewer').value}));progress()}function progress(){const a=data.queries.flatMap(q=>q.judgments);$('status').textContent=data.split+': '+a.filter(j=>j.grade!==null).length+' of '+a.length+' judgments reviewed. No training or evaluation occurs here.'}function render(){pos=Number($('goal').value);const q=data.queries[pos];$('title').textContent=q.profile.goal_text;$('context').textContent='Family: '+q.family_id+'; role: '+q.profile.role_id+'; industry: '+q.profile.industry_id;$('rows').replaceChildren();for(const j of q.judgments){const a=el('article');a.append(el('h3',j.code+' — '+j.title),el('p',j.description),el('small',j.source.id));const s=el('select');s.setAttribute('aria-label','Relevance for '+j.code);for(const [v,t] of [['','Unknown'],['3','3 — directly useful'],['2','2 — supporting'],['1','1 — tangential'],['0','0 — irrelevant']]){const o=el('option',t);o.value=v;s.append(o)}s.value=j.grade===null?'':String(j.grade);s.onchange=()=>{j.grade=s.value===''?null:Number(s.value);save()};const c=el('textarea');c.placeholder='Reason or uncertainty';c.value=j.comment||'';c.oninput=()=>{j.comment=c.value;save()};a.append(s,c);$('rows').append(a)}progress()}for(const [i,q] of data.queries.entries()){const o=el('option',(i+1)+' — '+q.profile.goal_text);o.value=i;$('goal').append(o)}const t=el('table');for(const q of data.family_review.goals){const tr=el('tr');tr.append(el('td',q.split),el('td',q.family_id),el('td',q.goal));t.append(tr)}$('families').append(t);for(const f of data.family_review.cross_split_similarity_flags){const a=data.family_review.goals.find(q=>q.id===f.a),b=data.family_review.goals.find(q=>q.id===f.b),l=el('label',a.goal+' / '+b.goal+' — Are these the same or closely related intent?'),s=el('select');for(const [v,text] of [['','Not checked'],['false','Different intent'],['true','Related; regroup before training']]){const o=el('option',text);o.value=v;s.append(o)}s.value=answers[f.id]===undefined?'':String(answers[f.id]);s.onchange=()=>{if(s.value==='')delete answers[f.id];else answers[f.id]=s.value==='true';save()};l.append(s);$('flags').append(l)}$('goal').onchange=render;$('reviewer').oninput=save;$('previous').onclick=()=>{$('goal').value=Math.max(0,pos-1);render()};$('next').onclick=()=>{$('goal').value=Math.min(data.queries.length-1,pos+1);render()};$('download').onclick=()=>{if(!$('reviewer').value.trim()){alert('Enter your actual name');return}const value={...data,packet_sha256:HASH,reviewer:$('reviewer').value.trim(),independent_reviewer:$('independent').checked,family_grouping_reviewed:$('family').checked,family_answers:answers};const u=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'})),a=el('a');a.href=u;a.download='duke-quality-'+data.split+'-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};render();</script></html>"""
    for split in ["train", "validation", "test"]:
        data = packet(split)
        page = template.replace(
            "__PACKET__", json.dumps(data).replace("<", "\\u003c")
        ).replace("__HASH__", json.dumps(sha(DATA / (split + ".packet.json"))))
        (out / (split + "-review.html")).write_text(page)
    (out / "README.txt").write_text(
        "Review train-review.html (12 goals, 96 judgments), then validation-review.html (4 goals, 32 judgments). Each goal has eight candidate descriptions; typically 5–10 minutes per goal, so plan roughly 1–2 hours in several sittings, not 20 minutes. Leave uncertainty unknown; incomplete pools block freezing rather than become negatives. Inspect all family goals and resolve every similarity flag. Arrange another reviewer for test-review.html (4 goals, 32 judgments); do not share trained model outputs with them. Download reviewed JSON and return it. No account, network or Python needed. No skill annotations required. Local drafts stay in this browser.\n"
    )
    with zipfile.ZipFile(
        ROOT / "output/compass-quality-review.zip", "w", zipfile.ZIP_DEFLATED
    ) as z:
        for file in out.iterdir():
            z.write(file, file.name)


def feature_rows(profile, index, metadata):
    from .ml import feature_rows as all_features

    rows = all_features(
        profile.model_copy(update={"method": "hybrid"}), index, None, False, True, False
    )
    names = plan()["feature_names"]
    enabled = set(metadata.get("feature_groups", names))
    for row in rows:
        row["x"] = [row["x"][FEATURES.index(n)] if n in enabled else 0.0 for n in names]
    return rows


def rank(index, profile, metadata, run_dir=None, bundle=None):
    if metadata["kind"] == "baseline":
        return baseline(
            index,
            profile,
            metadata["method"],
            metadata.get("career", False),
            metadata.get("industry", False),
        )
    rows = feature_rows(profile, index, metadata)
    if not rows:
        return []
    model = (
        bundle
        if bundle is not None
        else RankBundle(
            Path(run_dir) / (metadata["id"] + ".npz"),
            metadata,
            index.report["corpus_sha256"],
            plan()["feature_names"],
        )
    )
    values = model.score([r["x"] for r in rows])
    for row, value in zip(rows, values, strict=True):
        row["score"] = float(value)
    return canonical_rows(sorted(rows, key=lambda r: (-r["score"], r["course"]["id"])))


def summarize(raw):
    from .evaluation import bootstrap_by_family

    output = {
        k: float(np.mean([r[k] for r in raw]))
        for k in [
            "precision",
            "recall",
            "ndcg",
            "pooled_precision",
            "pooled_recall",
            "pooled_ndcg",
            "top5_judged_coverage",
        ]
    }
    times = [t for r in raw for t in r["latencies_ms"]]
    output.update(
        n=len(raw),
        families=len({r["family"] for r in raw}),
        latency_median_ms=float(np.median(times)),
        latency_p95_ms=float(np.percentile(times, 95)),
        family_bootstrap=bootstrap_by_family(raw),
    )
    return output


def paired_differences(reports, reference_id):
    """Resample intent families together, preserving paired query comparisons."""
    reference = next(r for r in reports if r["id"] == reference_id)
    reference_rows = {r["query_id"]: r for r in reference["raw"]}
    output = []
    for report in reports:
        families = {}
        for row in report["raw"]:
            families.setdefault(row["family"], []).append(
                row["ndcg"] - reference_rows[row["query_id"]]["ndcg"]
            )
        values = [float(np.mean(v)) for v in families.values()]
        rng = np.random.default_rng(20261209)
        samples = rng.choice(values, size=(1000, len(values)), replace=True).mean(
            axis=1
        )
        output.append(
            dict(
                id=report["id"],
                reference=reference_id,
                mean_family_ndcg_difference=float(np.mean(values)),
                percentile_95=np.percentile(samples, [2.5, 97.5]).tolist(),
                independent_units=len(values),
                limitation="Small family count and incomplete judgments; descriptive uncertainty, not a superiority claim.",
            )
        )
    return output


def evaluate(index, queries, metadata, run_dir=None, repeats=3):
    bundle = (
        None
        if metadata["kind"] == "baseline"
        else RankBundle(
            Path(run_dir) / (metadata["id"] + ".npz"),
            metadata,
            index.report["corpus_sha256"],
            plan()["feature_names"],
        )
    )
    raw = []
    for query in queries:
        profile = GoalProfile(**query["profile"])
        rank(index, profile, metadata, run_dir, bundle)  # warm-up excluded
        times = []
        for _ in range(repeats):
            start = time.perf_counter()
            rows = rank(index, profile, metadata, run_dir, bundle)
            times.append((time.perf_counter() - start) * 1000)
        ids = [r["course"]["opportunity_id"] for r in rows]
        labels = [
            dict(course_id=j["opportunity_id"], grade=j["grade"])
            for j in query["judgments"]
            if j["grade"] is not None
        ]
        known = {j["course_id"] for j in labels}
        pooled = [id for id in ids if id in known]
        primary = metrics(ids[:5], labels)
        conditional = metrics(pooled[:5], labels)
        raw.append(
            dict(
                query_id=query["id"],
                family=query["family_id"],
                **primary,
                **{"pooled_" + k: v for k, v in conditional.items()},
                top5_judged_coverage=len(set(ids[:5]) & known) / 5,
                latencies_ms=times,
                top_course_ids=[r["course"]["id"] for r in rows[:5]],
                top_opportunities=ids[:5],
                pool_ids=sorted(known),
            )
        )
    return dict(summary=summarize(raw), raw=raw)


def baseline_definitions():
    values = [
        dict(id=m, kind="baseline", method=m, career=False, industry=False)
        for m in ["lexical", "semantic", "hybrid"]
    ]
    values += [
        dict(
            id="hybrid-role-" + str(int(c)) + "-industry-" + str(int(i)),
            kind="baseline",
            method="hybrid",
            career=c,
            industry=i,
        )
        for c, i in [(True, False), (False, True), (True, True)]
    ]
    return values


def train(out):
    training, validation, manifest = development()
    p = plan()
    index = Index()
    if index.model is None:
        raise ValueError("Pinned encoder required")
    if (
        json.loads((DATA / "manifest.json").read_text())["corpus_sha256"]
        != index.report["corpus_sha256"]
    ):
        raise ValueError("Reviewed benchmark and catalog differ")
    if manifest["plan_sha256"] != sha(PLAN_FILE):
        raise ValueError("Frozen plan changed")
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose a fresh run directory")
    out.mkdir(parents=True, exist_ok=True)
    models = []
    reports = []
    for kind in ["linear", "mlp"]:
        for original in p["rank_configs"]:
            cfg = dict(original)
            if kind == "linear":
                cfg.update(hidden=[], dropout=0.0)
            net, scaler, result = fit_rank(
                training["queries"],
                validation["queries"],
                index,
                cfg,
                "pointwise",
                None,
                skill_features=False,
                plan=p,
                feature_names=p["feature_names"],
            )
            id = kind + "-" + cfg["id"]
            meta = dict(
                id=id,
                kind=kind,
                **export_rank(out / (id + ".npz"), net, scaler, result, index),
            )
            models.append(meta)
    chosen_mlp = max(
        [m for m in models if m["kind"] == "mlp"],
        key=lambda m: (m["validation_ndcg"], -m["validation_bce"]),
    )
    names = p["feature_names"]
    groups = {
        "no-career": {"role_semantic"},
        "no-industry": {"industry_semantic"},
        "no-context": {"role_semantic", "industry_semantic"},
        "no-semantic": {"semantic_cosine", "semantic_rank_percentile"},
        "no-lexical": {"tfidf_cosine", "lexical_rank_percentile"},
        "no-coverage": {"title_coverage", "description_coverage"},
    }
    for id, removed in groups.items():
        enabled = [n for n in names if n not in removed]
        net, scaler, result = fit_rank(
            training["queries"],
            validation["queries"],
            index,
            chosen_mlp["config"],
            "pointwise",
            None,
            skill_features=False,
            plan=p,
            feature_names=names,
            feature_groups=enabled,
        )
        models.append(
            dict(
                id="ablation-" + id,
                kind="mlp",
                ablation=True,
                **export_rank(
                    out / ("ablation-" + id + ".npz"), net, scaler, result, index
                ),
            )
        )
    choices = baseline_definitions() + models
    for meta in choices:
        reports.append(
            dict(id=meta["id"], **evaluate(index, validation["queries"], meta, out))
        )
    # Ablations diagnose the fixed selected full-feature MLP; do not promote an
    # ablation as another unconstrained search over the same validation set.
    eligible = [
        r
        for r in reports
        if not next(m for m in choices if m["id"] == r["id"]).get("ablation")
    ]
    preference = lambda r: (
        r["summary"]["ndcg"],
        r["summary"]["precision"],
        -next(i for i, m in enumerate(choices) if m["id"] == r["id"]),
    )
    winner = max(eligible, key=preference)
    selected = next(m for m in choices if m["id"] == winner["id"])
    selection = dict(
        protocol="reviewed-ranking-v4",
        selected=selected,
        choices=choices,
        validation_reports=reports,
        validation_paired_differences=paired_differences(reports, "hybrid"),
        corpus_sha256=index.report["corpus_sha256"],
        encoder_weights_sha256=encoder_checksum(),
        taxonomy_sha256=sha(ROOT / "config/v2/career_taxonomy.json"),
        feature_names=names,
        plan_sha256=sha(PLAN_FILE),
        benchmark_manifest_sha256=sha(DATA / "frozen/manifest.json"),
        development_hashes=manifest["hashes"],
        prepared_manifest_sha256=sha(DATA / "manifest.json"),
        test_opened=False,
    )
    dump(out / "selection.json", selection)
    return dict(
        selected=selected["id"], test_evaluated=False, validation=winner["summary"]
    )


def validate_winner(selection):
    choices = selection["choices"]
    reports = selection["validation_reports"]
    eligible = [
        r
        for r in reports
        if not next(m for m in choices if m["id"] == r["id"]).get("ablation")
    ]
    if not eligible or any(
        not np.isfinite([r["summary"]["ndcg"], r["summary"]["precision"]]).all()
        for r in eligible
    ):
        raise ValueError("Finite validation results required")
    best = max(
        eligible,
        key=lambda r: (
            r["summary"]["ndcg"],
            r["summary"]["precision"],
            -next(i for i, m in enumerate(choices) if m["id"] == r["id"]),
        ),
    )
    if selection["selected"] != next(m for m in choices if m["id"] == best["id"]):
        raise ValueError("Selection differs from declared validation winner")


def seal(run):
    run = Path(run)
    selection = json.loads((run / "selection.json").read_text())
    development()
    validate_winner(selection)
    if (run / "selection.seal.json").exists():
        raise ValueError("Already sealed")
    if selection["plan_sha256"] != sha(PLAN_FILE) or selection[
        "benchmark_manifest_sha256"
    ] != sha(DATA / "frozen/manifest.json"):
        raise ValueError("Plan or development benchmark changed")
    test = reviewed("test")
    validate_family_review(test)
    if not test["independent_reviewer"] or test["known"] != test["total"]:
        raise ValueError("Complete independent test review required")
    target = DATA / "frozen/test.json"
    if target.exists():
        raise ValueError("Test already sealed for this benchmark")
    dump(target, test)
    seal = dict(
        selection_sha256=sha(run / "selection.json"),
        test_sha256=sha(target),
        plan_sha256=sha(PLAN_FILE),
        prepared_manifest_sha256=sha(DATA / "manifest.json"),
    )
    dump(run / "selection.seal.json", seal)
    return seal


def test(run):
    run = Path(run)
    if not (run / "selection.seal.json").exists():
        raise ValueError("Seal validation selection before final evaluation")
    seal = json.loads((run / "selection.seal.json").read_text())
    selection = json.loads((run / "selection.json").read_text())
    if (
        seal["selection_sha256"] != sha(run / "selection.json")
        or seal["plan_sha256"] != sha(PLAN_FILE)
        or seal["prepared_manifest_sha256"] != sha(DATA / "manifest.json")
        or selection["benchmark_manifest_sha256"] != sha(DATA / "frozen/manifest.json")
        or seal["test_sha256"] != sha(DATA / "frozen/test.json")
    ):
        raise ValueError("Sealed selection/test changed")
    marker = DATA / "frozen/test-access.json"
    if marker.exists():
        raise ValueError("Final test already accessed; do not tune or rerun it")
    index = Index()
    verify_compatibility(index, selection)
    # Preflight exports before reserving test access; no final labels read here.
    profile = GoalProfile(goal_text="Database systems")
    for meta in selection["choices"]:
        rank(index, profile, meta, run)
    with marker.open("x") as f:
        json.dump({"selection_sha256": seal["selection_sha256"]}, f)
    data = json.loads((DATA / "frozen/test.json").read_text())
    reports = [
        dict(id=m["id"], **evaluate(index, data["queries"], m, run))
        for m in selection["choices"]
    ]
    result = dict(
        status="sealed-independent-test",
        seal=seal,
        preselected=selection["selected"]["id"],
        reports=reports,
        paired_differences=paired_differences(reports, "hybrid"),
        claim="Observed scores on a small incomplete human-reviewed pool; inspect family uncertainty. No post-test selection.",
    )
    dump(run / "final-test.json", result)
    return result


def verify_compatibility(index, selection):
    if (
        index.model is None
        or selection["corpus_sha256"] != index.report["corpus_sha256"]
        or selection["encoder_weights_sha256"] != encoder_checksum()
        or selection["feature_names"] != plan()["feature_names"]
        or selection["plan_sha256"] != sha(PLAN_FILE)
        or selection["taxonomy_sha256"] != sha(ROOT / "config/v2/career_taxonomy.json")
    ):
        raise ValueError("Selected model/corpus/encoder/feature schema incompatible")


class QualityModel:
    def __init__(self, index, record):
        self.index = index
        self.run = ROOT / record["run_dir"]
        self.selection = json.loads((self.run / "selection.json").read_text())
        if (
            sha(self.run / "selection.json") != record["selection_sha256"]
            or sha(self.run / "final-test.json") != record["report_sha256"]
        ):
            raise ValueError("Selected bundle changed")
        verify_compatibility(index, self.selection)
        self.metadata = self.selection["selected"]
        self.trained = self.metadata["kind"] != "baseline"
        self.version = record["selection_sha256"]
        self.bundle = None
        # Check the learned export now, rather than failing on the first request.
        if self.trained:
            self.bundle = RankBundle(
                self.run / (self.metadata["id"] + ".npz"),
                self.metadata,
                index.report["corpus_sha256"],
                plan()["feature_names"],
            )

    def rank(self, profile):
        return rank(self.index, profile, self.metadata, self.run, self.bundle)


def activate(run):
    if (ROOT / "models/v3/active.json").exists():
        raise ValueError(
            "Another model registry is active; explicitly archive it first"
        )
    run = Path(run).resolve()
    if not run.is_relative_to(ROOT.resolve()):
        raise ValueError("Release runs must live inside the project")
    selection = json.loads((run / "selection.json").read_text())
    seal = json.loads((run / "selection.seal.json").read_text())
    report = json.loads((run / "final-test.json").read_text())
    if (
        sha(run / "selection.json") != seal["selection_sha256"]
        or report["seal"] != seal
        or report["preselected"] != selection["selected"]["id"]
        or report["status"] != "sealed-independent-test"
        or selection["selected"]["id"] not in {r["id"] for r in report["reports"]}
    ):
        raise ValueError("No compatible sealed, actually evaluated selection")
    record = dict(
        protocol="reviewed-ranking-v4",
        run_dir=str(run.relative_to(ROOT.resolve())),
        selection_sha256=sha(run / "selection.json"),
        report_sha256=sha(run / "final-test.json"),
    )
    QualityModel(Index(), record)
    if ACTIVE.exists():
        dump(
            ACTIVE.parent / "promotions" / (sha(ACTIVE)[:16] + ".json"),
            json.loads(ACTIVE.read_text()),
        )
    dump(ACTIVE, record)
    return record


def audit():
    original = json.loads((ROOT / "data/reranker/human_audit.json").read_text())
    original_queries = {
        q["id"]: dict(q, split=split)
        for split in ["train", "validation", "test"]
        for q in json.loads((ROOT / "data/reranker" / (split + ".json")).read_text())[
            "queries"
        ]
    }
    bysplit = {s: 0 for s in ["train", "validation", "test"]}
    for item in original["items"]:
        bysplit[original_queries[item["query_id"]]["split"]] += 1
    from .review import status

    result = dict(
        original=dict(
            catalog_records=131,
            reviewed_pairs=24,
            reviewed_by_split=bysplit,
            agreements=21,
            changes=3,
            reviewer="Student, non-expert; not fully blinded",
            corrections_applied_to_frozen_training=False,
        ),
        expanded=dict(
            catalog_records=263,
            review_registry=status(),
            new_supervised_models_trained=any(
                (ROOT / "models/v4").glob("*/selection.json")
            ),
        ),
        new_protocol=dict(
            goals=20,
            judgments=160,
            train=96,
            validation=32,
            test=32,
            skill_labels_required=0,
            imported_review_counts={
                split: reviewed(split)["known"]
                if (DATA / "reviews" / (split + ".pointer.json")).exists()
                else 0
                for split in ["train", "validation", "test"]
            },
        ),
        policy="Do not reuse the old audit as independent generalization evidence. Unknown is not irrelevant. New training waits for complete reviewed development pools and sufficient positive/negative support.",
    )
    dump(DATA / "reports/label_audit.json", result)
    return result


def legacy_validation():
    from src.retrieval import Retriever
    from src.reranker import NeuralReranker
    from .evaluation import bootstrap_by_family

    retriever = Retriever()
    if retriever.model is None:
        raise ValueError(retriever.semantic_error)
    linear = NeuralReranker(retriever.pool, path=ROOT / "models/lecture_baseline")
    neural = NeuralReranker(retriever.pool, path=ROOT / "models/reranker")
    queries = json.loads((ROOT / "data/reranker/validation.json").read_text())[
        "queries"
    ]
    reports = []
    for method in ["lexical", "semantic", "hybrid", "linear", "neural"]:
        raw = []
        for q in queries:
            call = (
                (lambda: linear.rank(retriever, q["query"], q["completed"]))
                if method == "linear"
                else (lambda: neural.rank(retriever, q["query"], q["completed"]))
                if method == "neural"
                else (lambda: retriever.rank(q["query"], q["completed"], method))
            )
            call()
            times = []
            for _ in range(5):
                start = time.perf_counter()
                ranked = call()
                times.append((time.perf_counter() - start) * 1000)
            raw.append(
                dict(
                    query_id=q["id"],
                    family=q["family"],
                    **metrics([r["course"]["id"] for r in ranked], q["judgments"]),
                    latencies_ms=times,
                    top_codes=[r["course"]["code"] for r in ranked],
                )
            )
        reports.append(
            dict(
                method=method,
                n=len(raw),
                **{
                    k: statistics.mean(r[k] for r in raw)
                    for k in ["ndcg", "precision", "recall"]
                },
                latency_median_ms=float(
                    np.median([t for r in raw for t in r["latencies_ms"]])
                ),
                latency_p95_ms=float(
                    np.percentile([t for r in raw for t in r["latencies_ms"]], 95)
                ),
                family_bootstrap=bootstrap_by_family(raw),
                raw=raw,
            )
        )
    failures = []
    for q in queries:
        row = {
            r["method"]: next(x for x in r["raw"] if x["query_id"] == q["id"])
            for r in reports
        }
        failures.append(
            dict(
                goal=q["query"],
                family=q["family"],
                neural_ndcg=row["neural"]["ndcg"],
                semantic_ndcg=row["semantic"]["ndcg"],
                neural_top=row["neural"]["top_codes"],
                semantic_top=row["semantic"]["top_codes"],
            )
        )
    result = dict(
        scope="Original 131-record fixed catalog; all five methods on the same 10 validation goals and judgments. No new test evaluation. Models were already validation-selected, so these are optimistic development diagnostics, not an unbiased quality improvement.",
        label_provenance="Original AI-authored frozen judgments; 24-pair human audit separate and not applied",
        timing="Warm per-request query encoding/ranking; preloaded model/index, five timed repeats after warm-up; no HTTP/network/download time",
        reports=reports,
        representative_failures=sorted(failures, key=lambda r: r["neural_ndcg"])[:4],
    )
    dump(DATA / "reports/original_five_method_validation.json", result)
    legacy_check()
    return result


def diagnostics():
    index = Index()
    results = []
    for split in ["train", "validation", "test"]:
        for q in packet(split)["queries"]:
            profile = GoalProfile(**q["profile"])
            methods = {}
            times = {}
            for meta in baseline_definitions():
                baseline(
                    index, profile, meta["method"], meta["career"], meta["industry"]
                )
                durations = []
                for _ in range(3):
                    start = time.perf_counter()
                    rows = baseline(
                        index, profile, meta["method"], meta["career"], meta["industry"]
                    )
                    durations.append((time.perf_counter() - start) * 1000)
                methods[meta["id"]] = [r["course"]["code"] for r in rows[:5]]
                times[meta["id"]] = durations
            a = set(methods["lexical"])
            b = set(methods["semantic"])
            results.append(
                dict(
                    goal=q["profile"]["goal_text"],
                    id=q["id"],
                    split=split,
                    top_codes=methods,
                    latencies_ms=times,
                    lexical_semantic_overlap=len(a & b) / 5,
                )
            )
    result = dict(
        status="Ungraded baseline traces only; no relevance-quality metrics or improvement claims",
        model=index.model_info(),
        rows=results,
        review_priority="Inspect low lexical/semantic agreement, transferability, duplicate descriptions and context changes. Never infer ground truth from model agreement.",
    )
    dump(DATA / "reports/ungraded_baseline_diagnostics.json", result)
    return dict(status=result["status"], goals=len(results))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "audit",
            "prepare",
            "import",
            "freeze",
            "train",
            "seal",
            "test",
            "activate",
            "legacy-validation",
            "diagnostics",
        ],
    )
    parser.add_argument("--path")
    parser.add_argument("--run-dir")
    args = parser.parse_args()
    actions = {
        "audit": audit,
        "prepare": prepare,
        "import": lambda: import_review(args.path),
        "freeze": freeze,
        "train": lambda: train(args.run_dir),
        "seal": lambda: seal(args.run_dir),
        "test": lambda: test(args.run_dir),
        "activate": lambda: activate(args.run_dir),
        "legacy-validation": legacy_validation,
        "diagnostics": diagnostics,
    }
    if args.action in ["train", "seal", "test", "activate"] and not args.run_dir:
        parser.error("--run-dir is required")
    if args.action == "import" and not args.path:
        parser.error("--path is required")
    result = actions[args.action]()
    print(
        json.dumps(
            {
                k: v
                for k, v in result.items()
                if k not in ["reports", "representative_failures"]
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
