"""Reviewed-data ML training harness; no final-test labels opened by training.

AI-generated. Unknown labels are masked, scalers are train-only, and outputs are
new immutable run folders. This code is not a claim that new models were trained.
"""

import argparse
import copy
import hashlib
import json
import random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
from src.evaluate import metrics
from . import ROOT, DATA, CONFIG
from .ingestion import dump
from .retrieval import Index, MODEL_ID, MODEL_REVISION, SKILLS
from .schemas import GoalProfile

PLAN = json.loads((CONFIG / "training_plan.json").read_text())
FEATURES = PLAN["feature_order"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def seed(value):
    random.seed(value)
    np.random.seed(value)
    torch.manual_seed(value)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)


def development(task, folder=None):
    folder = Path(folder) if folder else DATA / "benchmark/frozen"
    manifest_path = folder / "manifest.json"
    if not manifest_path.exists():
        raise ValueError(
            "Actual reviews are not frozen. Review/import packets, then run python -m src.compass_v2.review freeze. No training has started."
        )
    manifest = json.loads(manifest_path.read_text())
    out = []
    for split in ["train", "validation"]:
        path = folder / f"{task}-{split}.json"
        if sha(path) != manifest["hashes"][path.name]:
            raise ValueError("Frozen development labels changed")
        out.append(json.loads(path.read_text()))
    return (*out, manifest)


def fresh_output(path):
    path = Path(path)
    if path.exists() and any(path.iterdir()):
        raise ValueError("Choose an empty, separately versioned model/run folder")
    path.mkdir(parents=True, exist_ok=True)
    return path


class Network(nn.Module):
    """Linear model with no hidden layers, or an MLP with ReLU hidden layers."""

    def __init__(self, inputs, outputs, hidden=(), dropout=0.0):
        super().__init__()
        layers = []
        size = inputs
        for width in hidden:
            layers.extend([nn.Linear(size, width), nn.ReLU(), nn.Dropout(dropout)])
            size = width
        layers.append(nn.Linear(size, outputs))
        self.layers = nn.Sequential(*layers)

    def forward(self, x):
        return self.layers(x)


def masked_bce(logits, targets, known, pos_weight=None):
    # Each course can have several skills (multi-label classification).
    # Only reviewed labels contribute to loss; unknown does not mean absent.
    if logits.shape != targets.shape or known.shape != targets.shape:
        raise ValueError("Skill label/logit/mask shapes must agree")
    if not known.any():
        raise ValueError("No explicitly judged labels in this batch")
    safe = torch.where(known, targets, torch.zeros_like(targets))
    if not torch.isfinite(safe).all() or torch.any((safe < 0) | (safe > 1)):
        raise ValueError("Known labels must be finite targets in [0,1]")
    loss = nn.functional.binary_cross_entropy_with_logits(
        logits, safe, pos_weight=pos_weight, reduction="none"
    )
    return loss.masked_select(known).mean()


def preference_pairs(grades):
    y = np.asarray(grades)
    return [
        (i, j)
        for i in range(len(y))
        for j in range(len(y))
        if np.isfinite(y[i]) and np.isfinite(y[j]) and y[i] > y[j]
    ]


def pairwise_loss(scores, pairs):
    # Prefer the more relevant course: increasing score[a] - score[b]
    # reduces this smooth ranking loss. Equal/unreviewed grades form no pair.
    if not pairs:
        raise ValueError("No unequal explicitly judged preferences")
    a = torch.tensor([p[0] for p in pairs], dtype=torch.long)
    b = torch.tensor([p[1] for p in pairs], dtype=torch.long)
    return nn.functional.softplus(-(scores[a] - scores[b])).mean()


def class_metrics(prob, y, mask, thresholds):
    predictions = prob >= np.asarray(thresholds)
    per = []
    total = np.zeros(3, dtype=int)
    for j, skill in enumerate(SKILLS["skills"]):
        known = mask[:, j]
        truth = y[known, j] > 0.5
        pred = predictions[known, j]
        tp = int(np.sum(truth & pred))
        fp = int(np.sum(~truth & pred))
        fn = int(np.sum(truth & ~pred))
        total += np.array([tp, fp, fn])
        precision = tp / max(1, tp + fp)
        recall = tp / max(1, tp + fn)
        f1 = 2 * tp / max(1, 2 * tp + fp + fn)
        per.append(
            dict(
                skill=skill["id"],
                judged=int(known.sum()),
                positive=int(truth.sum()),
                precision=precision,
                recall=recall,
                f1=f1,
            )
        )
    tp, fp, fn = total
    return dict(
        micro_f1=float(2 * tp / max(1, 2 * tp + fp + fn)),
        macro_f1=float(np.mean([p["f1"] for p in per if p["judged"]]))
        if any(p["judged"] for p in per)
        else None,
        per_skill=per,
    )


def skill_data(packet, index):
    position = {c["id"]: i for i, c in enumerate(index.pool)}
    ids = []
    x = []
    y = []
    mask = []
    for row in packet["courses"]:
        if row["course_id"] not in position:
            raise ValueError("Reviewed course missing from this corpus")
        ids.append(row["course_id"])
        x.append(index.embeddings[position[row["course_id"]]])
        values = [row["labels"][s["id"]] for s in SKILLS["skills"]]
        mask.append([v is not None for v in values])
        y.append([v or 0 for v in values])
    return (
        ids,
        np.array(x, dtype=np.float32),
        np.array(y, dtype=np.float32),
        np.array(mask, dtype=bool),
    )


def fit_skill(x, y, mask, vx, vy, vm, config, epochs=None):
    # x = course embeddings, y = skill targets, mask = reviewed entries.
    # vx/vy/vm are validation data and never receive gradient updates.
    seed(PLAN["seed"])
    active = ((y * mask).sum(0) >= 3) & (((1 - y) * mask).sum(0) >= 3)
    if not active.any():
        raise ValueError(
            "No skill has at least three reviewed positive and negative training examples"
        )
    mask = mask & active
    vm = vm & active
    if not vm.any():
        raise ValueError("No reviewed validation labels for the train-supported skills")
    pos = (y * mask).sum(0)
    neg = ((1 - y) * mask).sum(0)
    # Class weighting helps when reviewed negative examples outnumber positives.
    # These weights are calculated from training labels only.
    pw = torch.tensor(np.clip(neg / np.maximum(pos, 1), 0.1, 20), dtype=torch.float32)
    net = Network(x.shape[1], y.shape[1], config["hidden"], config["dropout"])
    optimizer = torch.optim.AdamW(
        net.parameters(), lr=config["lr"], weight_decay=config["weight_decay"]
    )
    loader = DataLoader(
        TensorDataset(torch.tensor(x), torch.tensor(y), torch.tensor(mask)),
        batch_size=PLAN["batch_size"],
        shuffle=True,
        generator=torch.Generator().manual_seed(PLAN["seed"]),
    )
    best = float("inf")
    state = None
    history = []
    wait = 0
    for epoch in range(epochs or PLAN["epochs"]):
        net.train()
        train = []
        for bx, by, bm in loader:
            if not bm.any():
                continue
            # Training step: clear old gradients, predict, measure error,
            # backpropagate, then update the learned weights.
            optimizer.zero_grad()
            loss = masked_bce(net(bx), by, bm, pw)
            if not torch.isfinite(loss):
                raise ValueError("Non-finite skill loss")
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1, error_if_nonfinite=True)
            optimizer.step()
            train.append(float(loss.detach()))
        # Evaluation disables dropout; no_grad avoids computing gradients.
        net.eval()
        with torch.no_grad():
            value = float(
                masked_bce(
                    net(torch.tensor(vx)), torch.tensor(vy), torch.tensor(vm), pw
                )
            )
        if not np.isfinite(value):
            raise ValueError("Non-finite skill validation loss")
        history.append(
            dict(
                epoch=epoch + 1,
                training_bce=float(np.mean(train)),
                validation_bce=value,
            )
        )
        if value < best:
            best = value
            state = copy.deepcopy(net.state_dict())
            wait = 0
        else:
            wait += 1
        # Early stopping keeps the best validation checkpoint instead of
        # assuming that more training always improves generalization.
        if wait >= PLAN["patience"]:
            break
    net.load_state_dict(state)
    net.eval()
    return net, active, history, best


def assign_oof_predictions(pool, course_ids, predictions, active, oof, available):
    """Give every exact-text alias the same held-out prediction and support mask."""
    byid = {c["id"]: c for c in pool}
    for course_id, values in zip(course_ids, predictions, strict=True):
        opportunity = byid[course_id]["opportunity_id"]
        for i, course in enumerate(pool):
            if course["opportunity_id"] == opportunity:
                oof[i] = values
                available[i] = active


def train_skills(out):
    train, val, manifest = development("skills")
    index = Index()
    if index.model is None:
        raise ValueError("Build the frozen semantic index before skill training")
    ids, x, y, mask = skill_data(train, index)
    vids, vx, vy, vm = skill_data(val, index)
    out = fresh_output(out)
    models = []
    for cfg in PLAN["skill_configs"]:
        net, active, history, loss = fit_skill(x, y, mask, vx, vy, vm, cfg)
        with torch.no_grad():
            prob = torch.sigmoid(net(torch.tensor(vx))).numpy()
        thresholds = []
        for j in range(y.shape[1]):
            choices = []
            for threshold in [0.2, 0.35, 0.5, 0.65, 0.8]:
                truth = vy[vm[:, j], j] > 0.5
                pred = prob[vm[:, j], j] >= threshold
                f1 = (
                    2
                    * np.sum(truth & pred)
                    / max(
                        1,
                        2 * np.sum(truth & pred)
                        + np.sum(~truth & pred)
                        + np.sum(truth & ~pred),
                    )
                )
                choices.append((f1, threshold))
            thresholds.append(
                max(choices, key=lambda r: (r[0], -abs(r[1] - 0.5)))[1]
                if active[j] and vm[:, j].any()
                else 1.0
            )
        result = dict(
            config=cfg,
            validation_bce=loss,
            validation=class_metrics(prob, vy, vm & active, thresholds),
            active_skills=active.tolist(),
            thresholds=thresholds,
            history=history,
        )
        torch.save(
            dict(
                state=net.state_dict(),
                config=cfg,
                active=active.tolist(),
                thresholds=thresholds,
            ),
            out / (cfg["id"] + ".pt"),
        )
        models.append((result, net))
    # Independent per-label TF-IDF logistic baseline: fit vocabulary on training courses only.
    vectorizer = TfidfVectorizer(
        stop_words="english", ngram_range=(1, 2), sublinear_tf=True
    )
    tx = vectorizer.fit_transform(
        [index.byid[id]["title"] + ". " + index.byid[id]["description"] for id in ids]
    )
    tv = vectorizer.transform(
        [index.byid[id]["title"] + ". " + index.byid[id]["description"] for id in vids]
    )
    lp = np.zeros_like(vy)
    supported = np.zeros(y.shape[1], dtype=bool)
    for j in range(y.shape[1]):
        known = mask[:, j]
        if (y[known, j] == 1).sum() < 3 or (y[known, j] == 0).sum() < 3:
            continue
        clf = LogisticRegression(
            class_weight="balanced", random_state=PLAN["seed"], max_iter=1000
        ).fit(tx[known], y[known, j])
        lp[:, j] = clf.predict_proba(tv)[:, 1]
        supported[j] = True
    lexical = class_metrics(lp, vy, vm & supported, [0.5] * y.shape[1])
    selected, net = min(models, key=lambda m: m[0]["validation_bce"])
    with torch.no_grad():
        all_prob = torch.sigmoid(net(torch.tensor(index.embeddings))).numpy()
    oof = all_prob.copy()
    available = np.tile(np.array(selected["active_skills"]), (len(index.pool), 1))
    fold_records = []
    # Out-of-fold features: a training course is predicted by a skill model
    # that did not train on that course's own labels.
    for fold, (ftrain, fhold) in enumerate(
        KFold(PLAN["skill_oof_folds"], shuffle=True, random_state=PLAN["seed"]).split(x)
    ):
        folded, fa, _, _ = fit_skill(
            x[ftrain], y[ftrain], mask[ftrain], vx, vy, vm, selected["config"]
        )
        with torch.no_grad():
            p = torch.sigmoid(folded(torch.tensor(x[fhold]))).numpy()
        # Catalog aliases can have different IDs but identical course text.
        # Leaving an alias on full-fit predictions would leak its group's label.
        assign_oof_predictions(
            index.pool, [ids[k] for k in fhold], p, fa, oof, available
        )
        fold_records.append(
            dict(
                fold=fold,
                fit_course_ids=[ids[i] for i in ftrain],
                held_out_course_ids=[ids[i] for i in fhold],
                held_out_opportunity_ids=[
                    index.byid[ids[i]]["opportunity_id"] for i in fhold
                ],
            )
        )
    np.savez_compressed(
        out / "course_skill_features.npz",
        predictions=all_prob,
        oof_predictions=oof,
        oof_available_mask=available,
        available_mask=np.tile(
            np.array(selected["active_skills"]), (len(index.pool), 1)
        ),
    )
    dump(
        out / "selection.json",
        dict(
            selected=selected,
            configurations=[m[0] for m in models],
            tfidf_linear_validation=lexical,
            oof_folds=fold_records,
            course_ids=[c["id"] for c in index.pool],
            skill_ids=[s["id"] for s in SKILLS["skills"]],
            skills_sha256=sha(CONFIG / "skills.json"),
            corpus_sha256=index.report["corpus_sha256"],
            encoder=MODEL_ID,
            encoder_revision=MODEL_REVISION,
            training_hashes={
                k: v
                for k, v in manifest["hashes"].items()
                if k.startswith("skills-") and "-test" not in k
            },
            test_opened=False,
            feature_file_sha256=sha(out / "course_skill_features.npz"),
            label_provenance="Actual imported reviews; see frozen packets. Unknown labels masked.",
        ),
    )
    print(
        "Skill models trained on actual reviewed development labels; held-out test remains unopened."
    )


def feature_rows(
    profile,
    index,
    skill_dir=None,
    training=False,
    role_context=True,
    skill_features=True,
):
    if skill_dir is not None and not Path(skill_dir).is_absolute():
        skill_dir = ROOT / skill_dir
    # Full candidate scoring is appropriate at this scale; no academic readiness feature.
    rows, _, _, _ = index.rank(profile, include_unmatched=True)
    skill_data = None
    if skill_features:
        if skill_dir is None:
            raise ValueError(
                "Reviewed skill model with OOF training features is required"
            )
        meta = json.loads((Path(skill_dir) / "selection.json").read_text())
        if (
            meta["corpus_sha256"] != index.report["corpus_sha256"]
            or meta.get("encoder") != MODEL_ID
            or meta["encoder_revision"] != MODEL_REVISION
            or meta["course_ids"] != [c["id"] for c in index.pool]
            or meta.get("skill_ids") != [s["id"] for s in SKILLS["skills"]]
            or meta.get("skills_sha256") != sha(CONFIG / "skills.json")
        ):
            raise ValueError(
                "Skill feature bundle does not match this corpus/encoder/vocabulary/order"
            )
        if (
            sha(Path(skill_dir) / "course_skill_features.npz")
            != meta["feature_file_sha256"]
        ):
            raise ValueError("Skill feature checksum mismatch")
        with np.load(Path(skill_dir) / "course_skill_features.npz") as archive:
            skill_data = {k: archive[k] for k in archive.files}
        positions = {c["id"]: i for i, c in enumerate(index.pool)}
        # Goal/role skill requests are explicit vocabulary matches, not inferred probabilities.
        goal_mask = np.array(
            [
                any(p in profile.goal_text.lower() for p in s["patterns"])
                for s in SKILLS["skills"]
            ]
        )
        from .schemas import CATEGORIES

        category = CATEGORIES.get(profile.career_category_id, {})
        role = next(
            (r for r in category.get("roles", []) if r["id"] == profile.role_id), {}
        )
        role_text = " ".join(
            role.get("emphasis") or category.get("topic_hints", [])
        ).lower()
        role_mask = np.array(
            [any(p in role_text for p in s["patterns"]) for s in SKILLS["skills"]]
        )
    for row in rows:
        g = rs = 0.0
        if skill_data is not None:
            i = positions[row["course"]["id"]]
            prob = skill_data["oof_predictions" if training else "predictions"][i]
            known = skill_data["oof_available_mask" if training else "available_mask"][
                i
            ]
            gm = goal_mask & known
            rm = role_mask & known
            g = float(prob[gm].mean()) if gm.any() else 0.0
            rs = float(prob[rm].mean()) if rm.any() else 0.0
        row["x"] = row["features"] + [
            row["role_semantic"] if role_context else 0.0,
            row["industry_semantic"],
            g,
            rs if role_context else 0.0,
        ]
    return rows


def fit_rank(
    train_queries,
    val_queries,
    index,
    config,
    objective,
    skill_dir,
    role_context=True,
    skill_features=True,
    optimizer_name="adamw",
    plan=None,
    feature_names=None,
    feature_groups=None,
):
    plan = PLAN if plan is None else plan
    feature_names = FEATURES if feature_names is None else feature_names
    enabled = set(feature_names if feature_groups is None else feature_groups)
    if not set(feature_names) <= set(FEATURES) or not enabled <= set(feature_names):
        raise ValueError("Unknown feature group")
    seed(plan["seed"])
    training = []
    validation = []
    for packet, output, is_train in [
        (train_queries, training, True),
        (val_queries, validation, False),
    ]:
        for query in packet:
            rows = feature_rows(
                GoalProfile(**query["profile"]),
                index,
                skill_dir,
                is_train,
                role_context,
                skill_features,
            )
            for row in rows:
                row["x"] = [
                    row["x"][FEATURES.index(name)] if name in enabled else 0.0
                    for name in feature_names
                ]
            byid = {r["course"]["id"]: i for i, r in enumerate(rows)}
            graded = [
                (byid[j["course_id"]], j["grade"] / 3)
                for j in query["judgments"]
                if j["grade"] is not None and j["course_id"] in byid
            ]
            if graded:
                output.append(dict(query=query, rows=rows, graded=graded))
    if not training or not validation:
        raise ValueError(
            "Both train and validation need actually reviewed eligible judgments"
        )
    x = np.array(
        [r["rows"][i]["x"] for r in training for i, y in r["graded"]], dtype=np.float32
    )
    y = np.array([y for r in training for i, y in r["graded"]], dtype=np.float32)
    # Fit normalization on judged training rows only. Validation/test must use
    # these same means and scales to avoid leaking information into fitting.
    scaler = StandardScaler().fit(x)
    tx = torch.tensor(scaler.transform(x), dtype=torch.float32)
    ty = torch.tensor(y)
    pairs = []
    offset = 0
    for row in training:
        pairs.extend(
            [
                (a + offset, b + offset)
                for a, b in preference_pairs([y for i, y in row["graded"]])
            ]
        )
        offset += len(row["graded"])
    net = Network(len(feature_names), 1, config["hidden"], config["dropout"])
    optimizer = (
        torch.optim.AdamW(
            net.parameters(), lr=config["lr"], weight_decay=config["weight_decay"]
        )
        if optimizer_name == "adamw"
        else torch.optim.SGD(
            net.parameters(),
            lr=config["lr"],
            momentum=0.9,
            weight_decay=config["weight_decay"],
        )
    )
    if objective == "pairwise":
        if not pairs:
            raise ValueError("No explicitly judged unequal relevance pairs")
        data = TensorDataset(torch.tensor(pairs, dtype=torch.long))
    else:
        data = TensorDataset(tx, ty)
    loader = DataLoader(
        data,
        batch_size=plan["batch_size"],
        shuffle=True,
        generator=torch.Generator().manual_seed(plan["seed"]),
    )
    best = (-1.0, -float("inf"))
    best_state = None
    history = []
    wait = 0
    for epoch in range(plan["epochs"]):
        net.train()
        losses = []
        for batch in loader:
            optimizer.zero_grad()
            if objective == "pairwise":
                pair = batch[0]
                loss = nn.functional.softplus(
                    -(net(tx[pair[:, 0]]).ravel() - net(tx[pair[:, 1]]).ravel())
                ).mean()
            else:
                loss = nn.functional.binary_cross_entropy_with_logits(
                    net(batch[0]).ravel(), batch[1]
                )
            if not torch.isfinite(loss):
                raise ValueError("Non-finite ranking loss")
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1, error_if_nonfinite=True)
            optimizer.step()
            losses.append(float(loss.detach()))
        net.eval()
        values = []
        val_losses = []
        with torch.no_grad():
            for row in validation:
                vx = torch.tensor(
                    scaler.transform(np.array([r["x"] for r in row["rows"]])),
                    dtype=torch.float32,
                )
                score = net(vx).ravel()
                order = sorted(
                    range(len(score)),
                    key=lambda i: (-float(score[i]), row["rows"][i]["course"]["id"]),
                )
                ids = []
                opportunities = set()
                for i in order:
                    c = row["rows"][i]["course"]
                    if c["opportunity_id"] not in opportunities:
                        opportunities.add(c["opportunity_id"])
                        ids.append(c["opportunity_id"])
                    if len(ids) == 5:
                        break
                labels = [
                    dict(
                        course_id=index.byid[j["course_id"]]["opportunity_id"],
                        grade=j["grade"],
                    )
                    for j in row["query"]["judgments"]
                    if j["grade"] is not None
                ]
                values.append(metrics(ids, labels)["ndcg"])
                gi = [i for i, y in row["graded"]]
                target = torch.tensor([y for i, y in row["graded"]])
                val_losses.append(
                    float(
                        nn.functional.binary_cross_entropy_with_logits(
                            score[gi], target
                        )
                    )
                )
        ndcg = float(np.mean(values))
        bce = float(np.mean(val_losses))
        if not np.isfinite([ndcg, bce]).all():
            raise ValueError("Non-finite ranking validation result")
        key = (ndcg, -bce)
        history.append(
            dict(
                epoch=epoch + 1,
                training_loss=float(np.mean(losses)),
                validation_ndcg=ndcg,
                validation_bce=bce,
            )
        )
        if key > best:
            best = key
            best_state = copy.deepcopy(net.state_dict())
            wait = 0
        else:
            wait += 1
        if wait >= plan["patience"]:
            break
    net.load_state_dict(best_state)
    net.eval()
    return (
        net,
        scaler,
        dict(
            config=config,
            objective=objective,
            optimizer=optimizer_name,
            role_context=role_context,
            skill_features=skill_features,
            feature_names=list(feature_names),
            feature_groups=[n for n in feature_names if n in enabled],
            validation_ndcg=best[0],
            validation_bce=-best[1],
            history=history,
            _export_probe=x[:32].tolist(),
        ),
    )


def export_rank(path, net, scaler, result, index):
    arrays = {
        "mean": scaler.mean_.astype(np.float32),
        "scale": scaler.scale_.astype(np.float32),
    }
    for i, layer in enumerate(m for m in net.layers if isinstance(m, nn.Linear)):
        arrays[f"w{i}"] = layer.weight.detach().numpy()
        arrays[f"b{i}"] = layer.bias.detach().numpy()
    np.savez_compressed(path, **arrays)
    probe = result.pop("_export_probe", None)
    names = result.pop("feature_names", FEATURES)
    metadata = dict(
        **result,
        weights_sha256=sha(path),
        feature_names=names,
        corpus_sha256=index.report["corpus_sha256"],
        encoder=MODEL_ID,
        encoder_revision=MODEL_REVISION,
        prediction="Relevance logit; not calibrated probability",
    )
    if probe:
        exported = RankBundle(path, metadata, index.report["corpus_sha256"], names)
        net.eval()
        with torch.no_grad():
            expected = (
                net(
                    torch.tensor(
                        scaler.transform(np.array(probe, dtype=np.float32)),
                        dtype=torch.float32,
                    )
                )
                .numpy()
                .ravel()
            )
        np.testing.assert_allclose(
            exported.score(probe), expected, rtol=1e-4, atol=1e-5
        )
        metadata["export_parity"] = (
            "Passed on up to 32 actual judged training feature rows"
        )
    return metadata


def train_rankers(out, skill_dir):
    train, val, manifest = development("relevance")
    index = Index()
    if index.model is None:
        raise ValueError("Build the pinned semantic index first")
    out = fresh_output(out)
    results = []
    for architecture, objective in [
        ("linear", "pointwise"),
        ("mlp", "pointwise"),
        ("mlp", "pairwise"),
    ]:
        for cfg in PLAN["rank_configs"]:
            cfg = dict(cfg)
            if architecture == "linear":
                cfg["hidden"] = []
                cfg["dropout"] = 0.0
            net, scaler, result = fit_rank(
                train["queries"], val["queries"], index, cfg, objective, skill_dir
            )
            id = f"{architecture}-{objective}-{cfg['id']}"
            meta = export_rank(out / (id + ".npz"), net, scaler, result, index)
            results.append(dict(id=id, **meta))
    best = max(results, key=lambda r: (r["validation_ndcg"], -r["validation_bce"]))
    selected_pointwise = max(
        (r for r in results if r["id"].startswith("mlp-pointwise")),
        key=lambda r: (r["validation_ndcg"], -r["validation_bce"]),
    )
    ablation = []
    for context in [False, True]:
        for skills in [False, True]:
            net, scaler, result = fit_rank(
                train["queries"],
                val["queries"],
                index,
                selected_pointwise["config"],
                "pointwise",
                skill_dir,
                context,
                skills,
            )
            id = f"ablation-role-{int(context)}-skills-{int(skills)}"
            ablation.append(
                dict(
                    id=id,
                    **export_rank(out / (id + ".npz"), net, scaler, result, index),
                )
            )
    optimizers = []
    for optimizer in ["sgd", "adamw"]:
        net, scaler, result = fit_rank(
            train["queries"],
            val["queries"],
            index,
            selected_pointwise["config"],
            "pointwise",
            skill_dir,
            optimizer_name=optimizer,
        )
        id = "optimizer-" + optimizer
        optimizers.append(
            dict(id=id, **export_rank(out / (id + ".npz"), net, scaler, result, index))
        )
    dump(
        out / "selection.json",
        dict(
            selected=best,
            architecture_tuning=results,
            factorial_ablation=ablation,
            optimizer_comparison=optimizers,
            skill_bundle=str(Path(skill_dir).resolve().relative_to(ROOT)),
            skill_selection_sha256=sha(Path(skill_dir) / "selection.json"),
            development_hashes={
                k: v
                for k, v in manifest["hashes"].items()
                if k in ["relevance-train.json", "relevance-validation.json"]
            },
            corpus_sha256=index.report["corpus_sha256"],
            test_opened=False,
            final_test="Not run; separate gate required",
            plan_sha256=sha(CONFIG / "training_plan.json"),
        ),
    )
    print(
        "Reviewed-development training complete. Final test remains unopened; no automatic application promotion."
    )


class RankBundle:
    def __init__(self, path, metadata, corpus_sha, expected_features=None):
        self.feature_names = (
            FEATURES if expected_features is None else expected_features
        )
        if (
            metadata["feature_names"] != self.feature_names
            or metadata["corpus_sha256"] != corpus_sha
            or metadata["encoder_revision"] != MODEL_REVISION
            or metadata["encoder"] != MODEL_ID
        ):
            raise ValueError("Incompatible rank bundle schema/corpus/encoder")
        if sha(path) != metadata["weights_sha256"]:
            raise ValueError("Rank weights checksum mismatch")
        with np.load(path, allow_pickle=False) as archive:
            self.mean = archive["mean"]
            self.scale = archive["scale"]
            self.layers = [
                (archive[f"w{i}"], archive[f"b{i}"])
                for i in range(len(metadata["config"]["hidden"]) + 1)
            ]
        if (
            self.mean.shape != (len(self.feature_names),)
            or self.scale.shape != self.mean.shape
            or np.any(self.scale <= 0)
            or not np.isfinite(self.mean).all()
            or not np.isfinite(self.scale).all()
        ):
            raise ValueError("Invalid feature scaler")
        size = len(self.feature_names)
        for width, (w, b) in zip([*metadata["config"]["hidden"], 1], self.layers):
            if (
                w.shape != (width, size)
                or b.shape != (width,)
                or not np.isfinite(w).all()
                or not np.isfinite(b).all()
            ):
                raise ValueError("Invalid network dimensions/parameters")
            size = width

    def score(self, x):
        x = np.asarray(x, dtype=np.float32)
        if (
            x.ndim != 2
            or x.shape[1] != len(self.feature_names)
            or not np.isfinite(x).all()
        ):
            raise ValueError("Expected finite rows in the declared feature order")
        x = (x - self.mean) / self.scale
        for i, (w, b) in enumerate(self.layers):
            x = x @ w.T + b
            x = np.maximum(x, 0) if i < len(self.layers) - 1 else x
        if not np.isfinite(x).all():
            raise ValueError("Non-finite model output")
        return x.ravel()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=["skills", "rankers"])
    p.add_argument("--out", required=True)
    p.add_argument("--skill-dir")
    args = p.parse_args()
    if args.task == "skills":
        train_skills(args.out)
    else:
        if not args.skill_dir:
            raise ValueError("--skill-dir is required for OOF skill features")
        train_rankers(args.out, args.skill_dir)


if __name__ == "__main__":
    main()
