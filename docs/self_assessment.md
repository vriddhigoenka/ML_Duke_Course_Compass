# Self assessment preparation

The current editable deliverable is docs/Duke_Course_Compass_Self_Assessment.docx,
filled from the student-updated template. It preserves Vriddhi Goenka and NetID
vg145 and expands the student's three reflection notes. The earlier
self_assessment_draft.docx is superseded.

The current form contains 15 completed candidate ML claims totaling 70/73.
Directions are 7/15 and cohesion 14/15, for a proposed 91/100 before pending
submission/video items. This is a self-assessment, not an awarded grade.
The template gives reflection 2 points although its heading and the handout say3;
the form retains the template wording and uses 2 conservatively.

| Candidate item | Rubric value | Evidence pointer |
|---|---:|---|
| Modular code with reusable functions and classes | 3 | src/server.py; src/rules.py |
| Used sentence embeddings for semantic retrieval | 5 | src/retrieval.py: rank |
| Measured and reported inference time | 3 | data/reranker/experiments/summary.csv |
| Used at least three appropriate evaluation metrics | 3 | src/evaluate.py: metrics |
| Error analysis with visualization and discussion | 7 | docs/evaluation.md; docs/assets/failure-analysis.png |
| Ablation of two independent design choices | 7 | data/evaluation/summary.csv |
| Substantive account of AI development tool use | 3 | ATTRIBUTION.md: AI development account |
| Completed project individually without a partner | 10 | Student and Project Information (one student) |
| Defined and trained a custom neural network architecture | 5 | src/train_reranker.py: RelevanceNetwork |
| Proper train validation test split with documented ratios | 3 | data/reranker/manifest.json |
| Systematic tuning of at least three configurations using validation | 5 | data/reranker/experiments/selection.json |
| Tracked and visualized training curves showing loss and metrics | 3 | docs/assets/reranker-training.png |
| Used appropriate data loading with batching and shuffling | 3 | src/train_reranker.py: run (DataLoader) |
| Compared multiple approaches quantitatively in a controlled experiment | 7 | data/reranker/experiments/summary.csv (v2 test) |
| Implemented gradient clipping for training stability | 3 | src/train_reranker.py: run (clip_grad_norm_) |

The 15th item is implemented gradient clipping, rather than the previously
proposed pretrained-mechanism video explanation, which is not recorded.
V1 two-factor ablation, V2 validation tuning, and the V2 held-out approach
comparison use distinct evidence; course staff determine claim eligibility.
No standalone baseline or preprocessing claim duplicates those selections.

Add the public repository URL and complete actual recordings, video links and
submission before checking those items. The AI-attribution documentation checkbox
is left unmarked to avoid duplicating the substantive ML attribution claim.
Review the expanded first-person reflections before submitting. Training and code
development assistance are explicitly attributed to Codex. The 24-pair human audit
is limited to train/validation data and does not establish expert test validation.
No deployment credit is claimed.
