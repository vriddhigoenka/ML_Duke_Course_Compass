# Goal-first rebuild status — December 8, 2026

The new app is a separate local edition at `http://127.0.0.1:8502`. The original
submission, original app, trained models and historical scores remain separate.
This is a working retrieval product with a prepared reviewed-data training
pipeline. It is not a completed new supervised-learning experiment.

| Milestone | Delivered | Remaining exit criteria |
| --- | --- | --- |
| 0: Archive and inspect | Hash manifest of 53 protected legacy files; original submission ZIP preserved; explicit source inventory | Complete for supplied sources |
| 1: Goal-first slice | Four goal types; 12 career categories and industries; role suggestions including four quant roles and forward-deployed engineering; free text remains primary; grouped results, evidence, saving, comparison, notes and exports | Broader user relevance review |
| 2: Academic ingestion | 367 source records; 263 eligible CS/ECE/Math/Statistics candidates; exact suffixes; versioned documents/pages and SQLite snapshot; selected 16 prerequisite rules and 43 academic mappings; AND/OR pathways | Complete degree audits, all-course prerequisites, live offerings and historical cohort coverage are not implemented |
| 3: Review and benchmark | 240 goals, 120 intent families, 2,880 ungraded relevance pairs; 229 unique course opportunities with 24 unknown skill labels each; grouped splits, import validation, local annotation and offline independent-test packet | Actual human labels, near-duplicate family review, independent test review and freeze |
| 4: Learned models | Prepared masked multi-label skill heads, TF-IDF skill baseline, out-of-fold skill features, linear/pointwise/pairwise rankers, validation selection, four-cell ablation and SGD/AdamW comparison; export parity checks | No new model has been trained. Sufficient reviewed positive/negative examples and real training runs are required |
| 5: Evaluation and selection | Prepared selection seal, one-time test-access gate, ranking metrics, family bootstrap and explicit model promotion | No new held-out scores, skill test report, human end-to-end group agreement or measured model improvement |
| 6: Advanced models | Kept extension boundaries | Cross-encoder training, encoder fine-tuning, PCA/clustering, calibrated uncertainty and generative RAG deferred pending evidence/data |
| 7: Release | Local runbook, pinned dependency additions, isolated-browser checks, review ZIP and local source archive; deployment files prepared | Repository pushed to GitHub; clean Linux installation, Docker build, hosted app deployment, reviewer handoff, videos and Gradescope submission remain unperformed |

Current ranking uses TF-IDF, frozen pretrained MiniLM embeddings, and reciprocal
rank fusion. Optional role/industry context uses small **provisional fixed
weights**, not learned or validation-selected weights. Topic hints use literal
catalog terms, not the prepared neural skill classifier. Core/supporting tiers
are provisional relevance tiers; verified missing prerequisites produce unlock
items. Unknown preparation remains unknown. These groups are not degree-core
designations or calibrated predictions.

The dataset goals and candidate pools are AI-authored proposals. Labels remain
null until a real reviewer supplies them. Test families are split before
paraphrasing, but an independent reviewer must still inspect semantic overlap
across the full family index. The prepared packet is substantial: 576 test
relevance judgments plus 1,104 held-out skill decisions. It is not a 20-minute
task or evidence of expert review. If that scope is impractical, design and
freeze a smaller **new version** before any test access; do not fabricate labels.

Relevance pools are incomplete, so future recall is pool-relative. Current
forward-deployed healthcare results can be broad AI/software courses; relevance
has not been optimized with new human labels. The product offers exploration,
not guaranteed hiring outcomes, medical advice or official graduation clearance.

Validation evidence is in `data/v3/reports/verification.json`. Historical scores
in the root README apply only to the original corpus and benchmark; they cannot
be transferred to this edition. See [the runbook](RUNBOOK.md) for the next steps.

The December 9 [ML audit](../ML_AUDIT.md) reproduced the original selected weights
and checked saved metric arithmetic. It also corrected duplicate-listing OOF
features and validation-selection sealing in the untrained pipeline.


## Smaller relevance protocol (December 9)

V4 prepares 20 goals / 160 unknown relevance grades without requiring the V3
skill-label dataset. Original V3 files and historical results are preserved.
No V4 real training, final evaluation or promotion has occurred. See
[ML quality](../ML_QUALITY.md) and [technical presentation notes](../quality_walkthrough.md).
