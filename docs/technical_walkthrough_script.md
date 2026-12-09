# Technical walkthrough for the trained project

Target 8–9 minutes. Video URL: [RECORD AND INSERT VIDEO URL]. Codex generated the
implementation; describe only the source review and changes you actually performed.

**0:00–0:45 — Problem and architecture.** Show the browser and system diagram.
Course discovery is retrieval/ranking; exact prerequisite and cohort rules are
separate. Offline ingestion/caching feeds online goal scoring. Profiles and
shortlists live in localStorage. There is no profile database.

**0:45–1:25 — Source evidence.** Open ingest.py and a normalized course record.
There are 131 discovery candidates and 367 supporting records. Preserve suffixes,
CSV-row IDs and PDF pages. Explain the Fall 2026 CS mapping boundary and ECE
2025 ambiguity. This is partial discovery, not a complete degree audit.

**1:25–2:20 — Frozen encoder mechanism.** Explain tokens, self-attention over
context, six MiniLM layers, mean pooling and normalized 384-dimensional vectors.
Cosine similarity becomes a dot product. The model authors trained the encoder;
its weights were not fine-tuned here. This mechanism explanation needs to be
understood and spoken, not just displayed in a script.

**2:20–3:00 — Baseline and fixed fusion.** Show TF-IDF and RRF in retrieval.py.
Distinctive terms and bigrams provide lexical evidence. Equal reciprocal ranks
1/(60+rank) combine different score scales. Exact completed codes are excluded
for all methods. A documented typical term is only a soft preference.

**3:00–4:15 — What was actually trained.** Open reranker.py and train_reranker.py.
Six features combine semantic/lexical scores, title/description coverage and rank
percentiles. A train-only scaler feeds the custom 6→8→4→1 network with 97
parameters. BCE on grade/3 targets produces gradients; backpropagation and AdamW
update this network in minibatches. MiniLM remains frozen. Scores are relevance
values, not calibrated eligibility probabilities.

**4:15–5:10 — Leakage control and tuning.** Show manifest.json and selection.json.
48 AI-authored goals in 24 families were divided into 28 train, 10 validation and
10 test goals; paraphrases stay together. There are 200/74/76 labeled pairs, with
explicit negatives. Three configurations were predeclared. Validation nDCG chose
the small model at epoch 65; it stopped at epoch 90. The test file was not opened
by the training module. Show actual loss/validation curves; the small selected
model has no dropout/weight decay even though other configurations tested them.

**5:10–6:00 — Actual results.** Show training_results.md or the app table. On v2
test, neural nDCG .810 vs semantic .779, hybrid .722 and lexical .615. Neural and
semantic P@5 .640 and relative-pool recall .695 match: an ordering gain, not more
coverage. V1 and v2 query sets differ. Labels are incomplete and AI-authored;
the subsequent student audit reviewed 24 training/validation pairs with 21 exact
agreements and three changes. It did not review the test set or change the frozen
experiment; do not call it expert validation.
Warm neural mean was about 7.63 ms, excluding HTTP, rendering and downloads.

**6:00–6:45 — Rules, grounding and failures.** Show an AND/OR prerequisite tree
and cohort gate. Default evidence extraction is deterministic; optional API code
was not exercised against a live API. The original unsupported guarantee query
exposes the absence of a learned abstention mechanism. Correlated descriptions,
missing fields, token truncation and incomplete labels remain limitations.

**6:45–7:30 — Verification and attribution.** Show tests/test_reranker.py and the
HTTP smoke output. Twenty tests passed, including split isolation, train-only
scaling, PyTorch/NumPy parity and exact exclusions. DOM emulation is not visual
browser QA. ATTRIBUTION.md records code generation, actual AI-agent fixes and
the dataset authorship. Personal reflection must describe your actual experience.

**7:30–8:15 — Design decisions and handoff.** The tiny network fits the small
dataset; exact scoring is sufficient for 131 courses. A local encoder avoids a
paid API dependency. No unrelated models were added. The Docker/Hugging Face
files are prepared, but Docker is unavailable and no public deployment happened.
End with the launch command and the remaining review, videos and repository
submission tasks.
