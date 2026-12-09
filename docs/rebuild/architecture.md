# Goal-first edition: implemented system

```mermaid
flowchart TD
  A[Registered catalog and academic PDF snapshots] --> B[Offline ingestion: stable course/page IDs and hashes]
  B --> C[Versioned JSON and SQLite catalog snapshot]
  C --> D[Offline frozen MiniLM course embeddings]
  U[Browser: goal, optional role/industry, background] --> API[FastAPI and Pydantic validation]
  API --> R[TF-IDF / semantic / reciprocal-rank fusion]
  C --> R
  D --> R
  R --> G[Display deduplication and provisional relevance tiers]
  C --> Q[Separate three-valued academic rules]
  Q --> G
  G --> E[Catalog quotes, preparation status, source references]
  E --> U
  U --> L[Browser-local shortlist, notes and profile]
  U --> F[Explicit feedback in local runtime SQLite]
```

The goal supplies the main retrieval signal. Career/industry are optional,
bounded context; they do not impose department filters. A pretrained transformer
encodes course text into 384-number vectors. Cosine similarity measures closeness
to the goal vector. TF-IDF measures weighted shared terms. Reciprocal-rank fusion
combines the rankings. Full scoring over 263 candidates is simple and appropriate
here; a distributed vector database is unnecessary at this size.

Academic rules run separately from relevance. An AND/OR tree checks exact course
codes and supported conditions. Results can be true, false or unknown. Missing
source coverage, approval and unverified grades stay unknown. The pathway expands
known prerequisites to at most three levels, preserves alternatives and detects
cycles. It is not a scheduling optimizer or official degree audit.

The browser uses plain JavaScript and a consistent Duke-branded table layout.
FastAPI returns typed JSON contracts, rejects extra fields and bounds body size.
A semaphore limits inference concurrency; a bounded in-process cache keys on
profile, corpus, taxonomy, rule, skill-vocabulary and model versions. Each worker
would have its own model/cache; no multi-worker scale test has been performed.
No account service, external LLM request or automatic feedback learning is used.

## Prepared supervised-learning branch — not executed

```mermaid
flowchart LR
  P[AI-authored ungraded review packets] --> H[Actual human labels and family review]
  H --> I[Validated imports and immutable reviewed files]
  I --> S[Frozen grouped train / validation / test]
  S --> T[Train-only fitting; validation model selection]
  T --> K[Masked multi-label skills and out-of-fold training features]
  K --> N[Linear / pointwise MLP / pairwise MLP relevance models]
  N --> V[Validation selection, context-skill ablation, optimizer comparison]
  V --> SEAL[Freeze selection]
  SEAL --> TEST[One-time independently reviewed final ranking test]
  TEST --> PROMOTE[Explicit compatible-bundle promotion]
```

Multi-label classification means one course may teach several skills at once.
Binary cross-entropy trains each judged skill; a mask prevents unknown labels
from becoming negatives. Out-of-fold predictions keep a training course's own
skill label out of the skill model generating that course's training features.
These safeguards do not replace independent relevance-family review.

The ranker consumes ten declared features. A linear scorer learns weighted
combinations; an MLP learns nonlinear combinations using hidden ReLU layers.
Pointwise training predicts individual graded relevance; pairwise training learns
that a more relevant course should score above a less relevant one. Backpropagation,
AdamW or momentum SGD, dropout, weight decay and validation early stopping are
prepared in the harness. Feature scaling fits judged training examples only.
No model output is a calibrated success probability.

Final evaluation is a separate command and cannot select an architecture using
test scores. Family bootstrap resamples intent families rather than treating two
paraphrases as independent evidence. The planned comparison is conditional on
this small catalog and incomplete judged pools; it cannot establish job outcomes.
See [current status](implementation_status.md) before describing a prepared
component as a completed experiment.
