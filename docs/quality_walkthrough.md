# Technical presentation update

Use this explanation alongside the existing technical deck. The historical slides describe the original model; the new review protocol is prepared work.

**What I built.** “Course Compass turns a learning goal into Duke course recommendations. The expanded app searches 263 catalog listings across CS, ECE, Math and Statistics. It uses catalog evidence and keeps prerequisite checks separate from relevance.”

**Where ML happens.** “TF-IDF learns useful word weights from the fixed catalog. A pretrained, frozen MiniLM transformer maps goals and course descriptions to 384-dimensional vectors. Cosine similarity measures semantic alignment. Reciprocal rank fusion combines keyword and semantic ranks. The original project also trained a small neural network to combine six signals.”

**What was actually trained.** “The original 131-record experiment trained a 97-parameter network. That model is historical evidence, not a validated model for the expanded corpus. Its labels were mainly AI-authored. My separate 24-pair development audit found three disagreements and did not alter the original experiment.”

**The comparison I can show.** “On the same original validation benchmark, nDCG@5 was .715 for TF-IDF, .763 for MiniLM, .778 for fusion, .796 for a linear scorer and .828 for the neural model. These are validation results, already used for development. I cannot claim that the differences generalize or prove a new improvement.”

**How I improved the experimental design.** “I prepared a smaller human review benchmark: 20 goal families and 160 relevance judgments. Unknown labels stay unknown. Training and validation need 128 completed judgments; an independent reviewer handles the 32 test judgments. Related goal intents must stay in one split.”

**How the next model is chosen.** “The pipeline compares the same baselines with an eight-feature linear scorer and small neural network. Scaling fits training pairs only. Validation selects the checkpoint and model, with early stopping and regularization. Controlled ablations test whether career, industry and each signal group help. These capabilities are implemented, but I have not trained a new human-supervised model yet.”

**How evaluation is protected.** “I freeze the selection before one untouched independent test. Reports include nDCG@5, Precision@5, pool-relative Recall@5, judged coverage, latency and family-level uncertainty. A small candidate pool cannot tell me recall across every relevant course.”

**Architecture.** “Offline ingestion builds course JSON and cached vectors. At runtime the browser sends the goal and context to FastAPI. Retrieval or a compatible selected scorer produces relevance rankings. A separate rules layer checks known prerequisites; uncertain prerequisites remain uncertain. The browser displays evidence and shortlist actions. A release registry checks corpus and model hashes before enabling the selected model.”

**Limitations.** “The current app is a prototype, not an official degree audit. The expanded ranker has no completed independent evaluation yet. The new benchmark is small, incomplete and based on authored scenarios. I will report an improvement only if the reviewed measurements support it.”

Questions to practice:

- Why no transformer fine-tuning? Frozen embeddings reduce compute and overfitting with very little supervision.
- Why a linear baseline? It tests whether nonlinear complexity adds value over the same features.
- Is fusion trained? No. It is a fixed rank-combination rule.
- Did career context help? Not established yet; controlled comparisons are prepared.
- Why not use the original weights directly? The expanded catalog changes the candidate distribution and feature calibration; compatibility and evaluation are required.
- What remains? Actual development review, an independent final review, training and validation selection, then one final test and promotion if supported.
