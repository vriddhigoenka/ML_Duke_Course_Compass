"""New-corpus baseline index. No old reranker is ever loaded.

AI-generated. Optional context is bounded, provisional and untrained. Course
encodings are an explicit offline job, not computed in request handling.
"""

import hashlib
import json
import re
import time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from src.retrieval import MODEL_ID, MODEL_REVISION, MODEL_PATH
from . import DATA, CONFIG, VERSION
from .ingestion import dump
from .schemas import CATEGORIES, INDUSTRIES

SKILLS = json.loads((CONFIG / "skills.json").read_text())


def catalog_topics(c):
    text = (c["title"] + " " + c["description"]).lower()
    result = []
    for skill in SKILLS["skills"]:
        found = [p for p in skill["patterns"] if p in text]
        if found:
            result.append(
                dict(
                    id=skill["id"],
                    label=skill["label"],
                    matched_terms=found,
                    provenance="Literal catalog-topic hint, not a learned skill prediction",
                )
            )
    return result


def corpus():
    return json.loads((DATA / "courses.json").read_text())


def index_key(courses):
    text = json.dumps(
        [(c["id"], c["title"], c["description"]) for c in courses], sort_keys=True
    )
    return hashlib.sha256(
        (text + MODEL_ID + MODEL_REVISION + VERSION).encode()
    ).hexdigest()


def encoder_checksum():
    registered = json.loads((MODEL_PATH.parents[0] / "model_manifest.json").read_text())
    weights = hashlib.sha256(
        (MODEL_PATH / "model.safetensors").read_bytes()
    ).hexdigest()
    if (
        registered["model"] != MODEL_ID
        or registered["revision"] != MODEL_REVISION
        or registered["weights_sha256"] != weights
    ):
        raise ValueError("Local encoder differs from the pinned model manifest")
    return weights


def build_index():
    from sentence_transformers import SentenceTransformer

    courses = [c for c in corpus() if c["candidate"]]
    if not (MODEL_PATH / "config.json").exists():
        raise ValueError(
            "Set up the explicitly pinned local MiniLM model first: python -m src.setup_model"
        )
    model = SentenceTransformer(str(MODEL_PATH), device="cpu", local_files_only=True)
    weights = encoder_checksum()
    vectors = model.encode(
        [c["title"] + ". " + c["description"] for c in courses],
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    folder = DATA / "index"
    folder.mkdir(exist_ok=True)
    np.savez_compressed(folder / "course_embeddings.npz", vectors=vectors)
    dump(
        folder / "manifest.json",
        dict(
            key=index_key(courses),
            encoder=MODEL_ID,
            revision=MODEL_REVISION,
            encoder_weights_sha256=weights,
            dimension=vectors.shape[1],
            rows=len(courses),
            course_ids=[c["id"] for c in courses],
            weights_note="Frozen pretrained encoder; no new relevance model trained",
            vectors_sha256=hashlib.sha256(
                (folder / "course_embeddings.npz").read_bytes()
            ).hexdigest(),
        ),
    )
    print(
        "Indexed",
        len(courses),
        "courses using",
        vectors.shape[1],
        "dimensional frozen embeddings.",
    )


class Index:
    def __init__(self, semantic=True):
        self.courses = corpus()
        self.pool = [c for c in self.courses if c["candidate"]]
        self.byid = {c["id"]: c for c in self.courses}
        self.bycode = {c["code"]: c for c in self.courses}
        # TF-IDF gives common words less weight. Bigrams also capture phrases
        # such as "machine learning" instead of treating every word separately.
        self.vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        self.lex = self.vectorizer.fit_transform(
            [c["title"] + ". " + c["description"] for c in self.pool]
        )
        self.model = None
        self.embeddings = None
        self.error = None
        self.report = json.loads((DATA / "ingestion_report.json").read_text())
        if semantic:
            try:
                folder = DATA / "index"
                manifest = json.loads((folder / "manifest.json").read_text())
                if (
                    manifest["key"] != index_key(self.pool)
                    or manifest["encoder"] != MODEL_ID
                    or manifest["revision"] != MODEL_REVISION
                ):
                    raise ValueError(
                        "Course embedding index is incompatible; rebuild it offline"
                    )
                if manifest.get("encoder_weights_sha256") != encoder_checksum():
                    raise ValueError(
                        "Embedding index encoder checksum differs; rebuild it offline"
                    )
                if (
                    hashlib.sha256(
                        (folder / "course_embeddings.npz").read_bytes()
                    ).hexdigest()
                    != manifest["vectors_sha256"]
                ):
                    raise ValueError("Embedding file checksum mismatch")
                with np.load(
                    folder / "course_embeddings.npz", allow_pickle=False
                ) as data:
                    self.embeddings = data["vectors"]
                if (
                    self.embeddings.shape != (len(self.pool), 384)
                    or not np.isfinite(self.embeddings).all()
                ):
                    raise ValueError(
                        "Invalid embedding dimensions or non-finite values"
                    )
                from sentence_transformers import SentenceTransformer

                self.model = SentenceTransformer(
                    str(MODEL_PATH), device="cpu", local_files_only=True
                )
            except Exception as error:
                self.error = str(error)[:250]
                self.embeddings = None

    def rank(self, profile, include_unmatched=False):
        start = time.perf_counter()
        q = profile.goal_text
        method = profile.method
        fallback = None
        if self.model is None and method != "lexical":
            fallback = (
                "Semantic model/index unavailable; explicitly using lexical baseline."
            )
            method = "lexical"
        complete = {
            c.code for c in profile.completed_courses if c.status == "completed"
        }
        allowed = [
            i
            for i, c in enumerate(self.pool)
            if c["code"] not in complete
            and (profile.preferences.allow_graduate_courses or c["graduate"] is False)
        ]
        lexical = (self.lex @ self.vectorizer.transform([q]).T).toarray().ravel()
        lr = sorted(allowed, key=lambda i: (-float(lexical[i]), self.pool[i]["id"]))
        sem = np.zeros(len(self.pool), dtype=np.float32)
        role = np.zeros(len(self.pool), dtype=np.float32)
        industry = np.zeros(len(self.pool), dtype=np.float32)
        category = CATEGORIES.get(profile.career_category_id)
        role_def = next(
            (
                r
                for r in (category or {}).get("roles", [])
                if r["id"] == profile.role_id
            ),
            None,
        )
        role_text = "; ".join(
            (role_def or {}).get("emphasis") or (category or {}).get("topic_hints", [])
        )
        industry_text = INDUSTRIES.get(profile.industry_id, {}).get("label", "")
        if method != "lexical":
            texts = (
                [q]
                + ([role_text] if role_text else [])
                + ([industry_text] if industry_text else [])
            )
            vectors = self.model.encode(
                texts, normalize_embeddings=True, show_progress_bar=False
            )
            # Both vectors are unit length, so their dot product is cosine
            # similarity: a measure of semantic closeness, not a probability.
            sem = self.embeddings @ vectors[0]
            j = 1
            if role_text:
                role = self.embeddings @ vectors[j]
                j += 1
            if industry_text:
                industry = self.embeddings @ vectors[j]
        sr = sorted(allowed, key=lambda i: (-float(sem[i]), self.pool[i]["id"]))
        lpos = {i: 1 - r / max(1, len(allowed) - 1) for r, i in enumerate(lr)}
        spos = {i: 1 - r / max(1, len(allowed) - 1) for r, i in enumerate(sr)}
        # Full scoring is small and preserves a text-only candidate branch.
        if method == "hybrid":
            # Reciprocal-rank fusion combines positions rather than mixing
            # TF-IDF and embedding scores with different numerical scales.
            base = {i: 0.0 for i in allowed}
            for ranking in [lr, sr]:
                for rank, i in enumerate(ranking, 1):
                    base[i] += 61 / (2 * (60 + rank))
        else:
            base = {
                i: float(lexical[i] if method == "lexical" else sem[i]) for i in allowed
            }
        scores = {
            i: base[i]
            + (0.04 * max(0.0, float(role[i])) if role_text else 0)
            + (0.01 * max(0.0, float(industry[i])) if industry_text else 0)
            for i in allowed
        }
        for i in allowed:
            if (
                profile.preferences.term
                and profile.preferences.term.lower() in self.pool[i]["typical"].lower()
            ):
                scores[i] *= 1.02
        ranked = sorted(allowed, key=lambda i: (-scores[i], self.pool[i]["id"]))
        ranked = [
            i
            for i in ranked
            if include_unmatched
            or lexical[i] > 0
            or (method != "lexical" and sem[i] >= 0.25)
        ]
        words = lambda text: (
            set(re.findall(r"[a-z]{2,}", text.lower())) - ENGLISH_STOP_WORDS
        )
        qw = words(q)
        denom = max(1, len(qw))
        return (
            [
                dict(
                    course=self.pool[i],
                    score=scores[i],
                    goal_score=base[i],
                    semantic=float(sem[i]),
                    lexical=float(lexical[i]),
                    features=[
                        float(sem[i]),
                        float(lexical[i]),
                        len(qw & words(self.pool[i]["title"])) / denom,
                        len(qw & words(self.pool[i]["description"])) / denom,
                        lpos[i],
                        spos[i],
                    ],
                    role_semantic=float(role[i]),
                    industry_semantic=float(industry[i]),
                    topics=catalog_topics(self.pool[i]),
                )
                for i in ranked
            ],
            dict(retrieval=round((time.perf_counter() - start) * 1000, 2)),
            method,
            fallback,
        )

    def model_info(self):
        return dict(
            mode="Frozen semantic + lexical baselines"
            if self.model
            else "Lexical-only baseline",
            semantic_available=self.model is not None,
            semantic_error=self.error,
            encoder=MODEL_ID,
            revision=MODEL_REVISION,
            corpus_sha256=self.report["corpus_sha256"],
            trained_ranker_available=False,
            skill_model_available=False,
            context_weights=dict(
                role=0.04,
                industry=0.01,
                status="Provisional fixed heuristic; not validation-selected",
            ),
            grouping="Provisional top-goal ranking tiers; not a learned relevance classifier",
            new_evaluation="Locked pending reviewed labels; old scores are historical only",
        )


if __name__ == "__main__":
    build_index()
