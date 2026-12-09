# Current self-assessment

The editable form is `Duke_Course_Compass_Self_Assessment.docx` (kept local).
The repository is https://github.com/vriddhigoenka/ML_Duke_Course_Compass.

The current form lists 15 proposed ML claims totaling 70/73. Following Directions
is 8/15 after restoring the README Evaluation section. Cohesion has 16 raw points,
capped at 15. The proposed total is **93/100**, not an awarded grade. Videos,
direct video links and Gradescope submission remain unchecked.

| # | ML claim | Points | Evidence |
| --- | --- | ---: | --- |
| 1 | Modular functions/classes | 3 | src/compass_v2/api.py; service.py |
| 2 | Sentence embeddings | 5 | src/compass_v2/retrieval.py: Index.rank |
| 3 | Measured inference time | 3 | data/reranker/experiments/summary.csv |
| 4 | Three task metrics | 3 | src/evaluate.py: metrics |
| 5 | Error analysis and visualization | 7 | docs/evaluation.md; docs/assets/failure-analysis.png |
| 6 | Two-factor ablation | 7 | data/evaluation/summary.csv |
| 7 | Appropriate preprocessing | 3 | src/compass_v2/ingestion.py: run |
| 8 | Solo project | 10 | Student information; ATTRIBUTION.md |
| 9 | Custom trained neural network | 5 | src/train_reranker.py: RelevanceNetwork |
| 10 | Grouped train/validation/test split | 3 | data/reranker/manifest.json |
| 11 | Three validation-selected configurations | 5 | data/reranker/experiments/selection.json |
| 12 | Training curves | 3 | docs/assets/reranker-training.png |
| 13 | Batching and shuffling | 3 | src/train_reranker.py:104 |
| 14 | Controlled approach comparison | 7 | data/reranker/experiments/summary.csv |
| 15 | Gradient clipping | 3 | src/train_reranker.py:113 |

Training/curve/tuning claims concern the original completed experiment. The
expanded models are prepared code awaiting actual reviewed data. Attribution is
claimed once in Following Directions; the short attribution account is no longer
listed as a separate ML claim. The template's reflection row gives 2 points, so
this form uses 2 even though its heading says 3. Staff determine eligibility and
whether the experimental work is sufficiently distinct under one-work/one-item.

[ML audit](ML_AUDIT.md) documents numerical checks and limitations. Labels are
mostly AI-authored; the original student audit covers only 24 development pairs
and does not establish independent test or advisor validation.
