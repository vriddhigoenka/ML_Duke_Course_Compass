# Understand and explain Duke Course Compass

The supervised extension is now implemented. Read `reranker_walkthrough.md` and
`training_results.md` alongside this guide: MiniLM remains frozen, while a separate
97-parameter relevance network was actually trained. Legacy ten-query results
below remain a separate historical experiment.

This guide describes the actual implementation, including limitations. It was
AI-authored to help you study; rehearse in your own words and review the code.
Syllabus reference: `references/2026-08-ECE386-Syllabus-3.pdf`, especially p. 2
for concepts and pp. 4–6 for project requirements. The detailed point rubric is in the subsequently supplied
`references/Final Project Handout – Intro to Applied ML - Dashboard.pdf`.
See `rubric_review.md` for the item-level assessment.

## 1. Your project in one sentence

“Duke Course Compass is a content-based course discovery system that combines
keyword retrieval with a pretrained transformer encoder, then adds source-backed
preparation and requirement information so students can explore courses responsibly.”

The input is a learning goal plus interests, completed courses, major, year and an
optional preferred term. The output is roughly five ranked real catalog records,
evidence, conservative checks, and a shortlist. This is a retrieval/ranking problem.
The initial retrieval stage has no training target, and no interaction history
is used. The later supervised scorer learns catalog-content relevance from
explicit goal-course judgments; it does not predict student grades. It is not a collaborative-filtering recommendation system.

## 2. ML concepts mapped to the syllabus

| Syllabus topic (p. 2) | What this project actually uses | What you should say |
|---|---|---|
| Python, NumPy, vectors/matrices | Sparse TF-IDF matrix, dense embeddings, dot products, vectorized scores | “I compare a query vector against a matrix of course vectors.” |
| Testing and validation | Four development goals, six held-out test goals; graded relevance labels | “I evaluated ranking on separate development and test queries.” |
| Deep networks, PyTorch, transfer learning | An existing network reused as a frozen feature extractor | “I transferred a pretrained model to a new retrieval application; I did not fine-tune it.” |
| Attention and transformer encoders | Six-layer MiniLM/BERT-style sentence encoder, 384-dimensional output | “The encoder uses attention to form contextual token representations.” |
| Hugging Face, open-source models | Pinned `all-MiniLM-L6-v2` revision, local weights and cached embeddings | “I reused and attributed a pretrained model through Sentence Transformers.” |
| Contrastive learning | Part of the downloaded encoder's upstream training, per its model card | “The model authors trained sentence similarity representations; I use the result.” |
| Prompt engineering / generative LMs | Optional API quote selector and three prompt designs implemented; real API experiments unrun | “The default system extracts evidence deterministically. The optional LLM path is unvalidated against a live API.” |
| Societal/ethical issues | Source provenance, cohort gating, no graduation claim, AI attribution, uncertain eligibility | “Similarity does not establish eligibility, availability, or academic credit.” |
| Neural optimization and validation | The separate relevance scorer uses BCE, backpropagation, AdamW, minibatches, and validation selection | MiniLM remains frozen; dropout/weight decay were tested in other configurations, not used by the selected small model. |
| CNNs, object detection, diffusion, reinforcement learning | Not used | A focused NLP retrieval project does not need every course topic. |

### TF-IDF: the transparent baseline

TF-IDF represents each course as weights for vocabulary features. “Memory” is one
feature, and “memory management” can be a bigram feature. A word appearing in
almost every course is less informative than a word appearing in a few courses.

In `src/retrieval.py`, `TfidfVectorizer` uses English stop words, unigrams and
bigrams, sublinear term frequency, and default L2 normalization. The approximate
weight structure is:

```
tf = 1 + log(term_count), for a term that appears
idf = log((1 + number_of_courses) / (1 + document_frequency)) + 1
weight = tf × idf, then L2-normalize each course/query vector
lexical_score = course_vector · query_vector
```

This last dot product is cosine similarity because both vectors are normalized.
The vectorizer learns a vocabulary and document-frequency statistics from catalog
text; it does not learn relevance from the evaluation labels. It is reasonable to
index all candidate courses before evaluating held-out queries: the corpus is the
search collection, not held-out training labels.

**Example:** “processes and memory management” has explicit word overlap with the
operating-systems description. TF-IDF is fast and explainable. It can miss related
concepts expressed with different words and can reward a word that appears only
in a prerequisite sentence.

**Say:** “TF-IDF is my classical information-retrieval baseline, rather than a
second trained neural network.”

### Embeddings and the transformer encoder

The model maps text to a vector of **384 numbers**. Those numbers are learned
features; there is no justified claim that one coordinate means “robotics” or that
another means “finance.” Similar meanings should be nearby in the learned space.

Actual downloaded configuration: six transformer layers, twelve attention heads,
hidden size 384, mean pooling, and normalized output. The backbone is an encoder,
not an autoregressive chat decoder. It represents an entire input rather than
generating a response one token at a time.

At a conceptual level:

```
title + description
  → subword tokens and embeddings
  → transformer self-attention layers
  → contextual token vectors
  → mean pooling over valid tokens
  → normalize to unit length
  → one 384-number course vector
```

Attention allows a token's representation to depend on surrounding tokens. A
standard attention block uses `softmax(QKᵀ / sqrt(d_k))V`. You do not implement this
formula manually; it runs inside the pretrained encoder. Pooling averages the
contextual token representations while respecting the attention mask. The model
card says input longer than 256 word pieces is truncated by default, so long
descriptions may lose details even though the backbone position limit is larger.

The upstream model card describes contrastive learning on sentence pairs. The
objective encourages related sentence representations to be distinguishable from
unrelated examples. **That training was performed by the model authors.** The encoder
code uses `encode`, not an optimizer, loss function or backpropagation loop. The
separate `train_reranker.py` does train a custom downstream relevance network.

At request time the same encoder maps the student's query to a vector. For
normalized course vector `c` and query `q`, cosine similarity becomes `c · q`.
The scores are similarities, not probabilities of relevance, eligibility, or
student success. The system performs top-k vector retrieval, not a trained
k-nearest-neighbor classifier.

**Say:** “This is pretrained representation learning applied through frozen
inference. I did not train or fine-tune MiniLM on Duke course data.”

### Hybrid ranking and reciprocal rank fusion

Lexical and semantic scores have different distributions. A score of .3 from one
method need not mean the same thing as .3 from another. RRF uses rank positions:

```
hybrid_score(course) = 1/(60 + lexical_rank) + 1/(60 + semantic_rank)
```

Both branches have equal weight; ranks start at one. The constant 60 softens how
much adjacent top ranks differ. It is a fixed design parameter, not a learned
weight or neural regularizer. A hypothetical course ranked 2nd lexically and 1st
semantically gets `1/62 + 1/61 ≈ .03252`. This example is arithmetic, not a measured
course result.

Completed courses are excluded **before** ranking positions are fused. Preferred
term multiplies a score by 1.02 only when the term appears in the documented
typical-offering string. It is a weak preference and cannot prove availability.
The term bonus is off in all saved retrieval experiments.

Hybrid is a testable design choice, not an automatic improvement. In the saved
held-out results, semantic retrieval scored higher than hybrid. The app's initial
hybrid default was not changed after looking at the test set. Even semantic-only
mode computes a lexical score for returned diagnostics, but lexical score does
not contribute to its ordering; the ablation turns off contribution, not compute.

### Grounding and the optional LLM path

Default explanations select the catalog sentence with the most overlapping goal
terms, list shared terms, and retain the actual source row. These are deterministic
explanations, not LLM-generated prose, model feature attributions, or a guarantee
that the sentence explains the encoder's internal decision.

With explicitly enabled API credentials, a generative model may select a short
verbatim description excerpt. Returned course/source IDs must match, and the quote
must occur exactly in that course's description. Failures fall back to the default.
No free-form generated prerequisite or requirement claim is accepted. Exact quote
validation proves source containment, not that the quote is relevant or that every
source statement is current.

This is a retrieval-grounded evidence flow. Avoid presenting the default app as an
LLM advisor, a generative RAG chatbot, or an evaluated prompt-engineering study.
Three prompts exist, but no live API prompt study has been run.

### Evaluation and ablation

The query split was fixed before experiments: four development queries and six
held-out test queries. No model was trained on them. Development queries support
design/debugging; test queries provide an honest small held-out comparison.
Repeatedly selecting parameters after seeing test scores would turn test into
development and weaken that claim.

- **Precision@5:** fraction of the five returned slots with labeled grade ≥2.
- **Recall@5:** fraction of the limited labeled grade ≥2 course pool retrieved.
- **nDCG@5:** graded relevance weighted toward the top ranks, normalized against
  the ideal ordering of labeled courses. Gains are `2^grade−1`.

A hypothetical list with three relevant courses has P@5 .6. If the label pool
contains four relevant courses, recall is .75. nDCG distinguishes putting a
directly relevant course first from putting it fifth. These examples are metric
explanations, not additional measured results.

Actual title-on test results:

| Method | P@5 | Recall@5 | nDCG@5 |
|---|---:|---:|---:|
| Lexical | .367 | .511 | .596 |
| Semantic | .567 | .733 | .748 |
| Hybrid | .467 | .633 | .646 |

Two independent design factors were controlled: title inclusion on/off, and
lexical contribution on/off (semantic vs hybrid). Six configurations × ten goals
produce sixty raw ranking outputs, with three timed warm calls each. No query
result is an independent human judgment: labels were AI-authored from descriptions
and need review. Unjudged courses score zero, which can unfairly penalize good
discoveries. One empty-label unsupported request receives metric zero by convention.
Cross-listed/similar descriptions are correlated results, not independent coverage.

**Say:** “The ablations test which parts of my retrieval design contribute under
this fixed protocol. They do not prove the app improves students' academic outcomes.”

### Deterministic rules are a separate kind of reasoning

COMPSCI 310 has an explicitly encoded rule:

```
COMPSCI 201 AND (COMPSCI 210D OR COMPSCI 250D OR ECE 250D)
```

Exact selected completion codes evaluate a tree. A true result is **Appears
satisfied**; a false result is **Known prerequisites missing**; an absent or
unresolved condition is **Needs verification**. Synthetic X/Y fixtures test the
three-valued AND/OR logic without inventing Duke rules. This is software logic,
not a model learned from data. Requirement mapping also checks program and cohort.

The ranking does not filter out courses for missing prerequisites, because this
is exploration and students may want to understand longer-term options. The card
surfaces preparation status so the student can interpret the recommendation.

## 3. Systems design: two paths that meet at recommendation time

```mermaid
flowchart TB
  subgraph preparation[Preparation before student requests]
    Raw[Original CSV and two degree PDFs] --> Ingest[ingest.py: normalize rows and extract pages]
    Ingest --> Courses[Course JSON: exact codes and row provenance]
    Ingest --> Chunks[PDF page chunks]
    Chunks --> Curate[build_rules.py: curated evidence and assertions]
    Curate --> Rules[Separate prerequisite and requirement rules]
    Weights[setup_model.py: pinned pretrained encoder] --> Init[Retriever initialization]
    Courses --> Init
    Init --> Indexes[TF-IDF matrix and cached course embeddings]
  end
  subgraph requests[Local application]
    Browser[Browser profile and shortlist UI] <--> Storage[Browser localStorage]
    Browser -->|POST /api/recommend| API[Python local HTTP server]
    API --> Rank[Exact completion exclusions and lexical / semantic / hybrid ranking]
    Indexes --> Rank
    Rank --> Check[Add preparation and cohort-specific evidence]
    Rules --> Check
    Check --> Explain[Deterministic catalog evidence]
    Explain -. Optional explicit enablement .-> LLM[API quote selection with validation]
    Explain --> JSON[Response: five real catalog records and evidence]
    LLM --> JSON
    JSON --> Browser
  end
```

**Why separate preparation from request-time work?** Course descriptions change
less often than goals. Encoding all courses once saves repeated neural inference.
At request time only the new query needs encoding. TF-IDF is rebuilt in memory
on startup; semantic course embeddings are persisted to disk with text/model cache
keys. Model weights are downloaded during setup, never implicitly during a request.

**Why no vector database?** There are only 131 candidate rows. A 131×384 matrix
has 50,304 float entries, approximately 196.5 KiB at float32 before compression.
A direct matrix-vector product is simple and exact for this scale. A database,
approximate index or distributed system would add operational work without an
established need. NumPy and SciPy matrices are sufficient.

**Where is state?** Course/rule JSON and model artifacts live on disk. Matrices and
the encoder live in the server process. Student profile and shortlist live in the
browser's per-origin localStorage; there is no account database or cloud sync.
The backend receives the profile for a request but has no profile persistence
code. With default settings the inference stays local; optional API enablement
sends goal text and selected course descriptions to OpenAI.

**Which API does what?**

| Endpoint | Purpose |
|---|---|
| GET `/` and static paths | HTML, CSS, JavaScript and the local Duke logo |
| GET `/api/catalog` | 367 selectable supporting records and model-mode status |
| POST `/api/recommend` | Ranked candidates, preparation, requirement evidence and retrieval time |
| POST `/api/inspect` | Current-profile checks for two shortlist IDs; no need to rerank |
| GET `/api/evaluation` | Saved real experiment results for the optional view |

**Trace one request:** Select CS/2026, mark COMPSCI 201 and 250D completed, and
enter “I want to understand how an operating system schedules processes and
manages memory.” JavaScript posts those fields. Python concatenates goal and
interest chips, excludes exact completed codes, scores the remaining ECE/CS pool,
fuses rankings, and keeps five. Only then it evaluates preparation and program
mapping. A deterministic excerpt is attached. The browser renders text, and a
save action stores the result's CSV-row ID locally. Comparison sends saved IDs
and the current profile to `/api/inspect`.

**Reliability choices:** missing model means an explicit lexical-only mode;
semantic requests never silently become lexical. Missing conditions remain
unknown. API errors fall back. HTML text insertion uses `textContent`. Static
paths are allowlisted, and the server binds to `127.0.0.1`. This local server has
not been designed or evaluated as a multi-user production deployment. If deployed
later, process lifecycle, concurrent inference limits, TLS, input limits, private
profile handling, model warm-up and monitoring need their own design.

## 4. How the application was built

1. **Inspect sources first.** The workspace was empty. The catalog was parsed with
   Python CSV inspection and the PDFs were extracted; selected rule pages were
   rendered and visually inspected by the AI agent. Suffix/cohort conflicts were
   identified before writing deterministic mappings.
2. **Normalize without inventing fields.** The ingestion script preserved exact
   string codes, source-row identities and original excerpts. Supporting subjects
   remain selectable, but discovery stays in ECE/COMPSCI. PDF text and curated
   rules were stored separately. Original file hashes were saved.
3. **Build an understandable baseline.** TF-IDF provided working recommendations
   with exact completed exclusions and no API dependence.
4. **Add frozen semantic inference and fusion.** The small pretrained encoder was
   downloaded, pinned, cached, and used on CPU. RRF combined ranked lists without
   inventing a calibration between cosine score scales.
5. **Add source logic and evidence.** Thirteen prerequisite trees and selected
   requirement mappings were curated. Unknown conditions, suffix mismatches and
   unsupported cohorts stayed explicit. Deterministic evidence remained default.
6. **Build the workspace.** Plain HTML/CSS/JS provided searchable completions,
   presets, results, localStorage, a shortlist, comparison and an optional technical
   view. A small standard-library Python server avoided a heavy web stack.
7. **Evaluate before adding more models.** Frozen AI-authored labels, identical
   candidate policies, six configurations, graded metrics, raw outputs and latency
   measurements established actual strengths and failures. Semantic beat hybrid
   on held-out nDCG; that result was kept rather than tuned away.
8. **Verify and document.** Thirteen core tests, HTTP smoke and a separate DOM
   emulation test passed. Browser access was unavailable, so no visual browser QA
   was claimed. Setup, provenance, limitations, video scripts and attribution were
   saved. The later branding update uses the user's supplied unaltered wordmark.

Codex generated code, labels and documentation. The syllabus permits agentic AI
for this final project with attribution. Your responsibility is to inspect the
work, understand these decisions, test the visible app and accurately describe
your actual role. Do not say you manually implemented or trained parts you did not.

## 5. File reading order for a technical rehearsal

Read `src/server.py` to see the request flow; `src/retrieval.py` for the ML core;
`src/rules.py` and `src/build_rules.py` for exact logic; `src/explanations.py` for
grounding; `src/evaluate.py` and `data/evaluation/results.json` for measurements;
then `src/web/app.js` for persistence and comparison. `src/ingest.py` explains how
the evidence entered the system. Use `demo_prep.md` for your recording rehearsal.

The trained scorer is a separate optional branch after shared retrieval-signal
extraction. Its architecture, true training split, tuning results and checkpoint
trace are explained in `reranker_walkthrough.md`. Deployment remains preparation
only at the user's request; Docker has not been built or publicly hosted.
