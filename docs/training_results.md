# Supervised relevance scorer experiment

Scope: these completed experiments use the original 131-course edition. The v1/v2 names below identify benchmarks, not the current `src/compass_v2` app. The expanded 263-course edition has no new supervised results.

A separate custom neural network learns to combine six relevance signals. The
pretrained MiniLM encoder is unchanged; this is not encoder fine-tuning. Original
v1 results remain in data/evaluation/results.json. V2 scores must not be compared
to v1 as though the query sets were identical.

## Frozen data and protocol

Forty-eight new-worded goals form 24 intent families with two paraphrases each.
Entire families are assigned to one split: 28 train queries (14 families, 58.3%),
10 validation queries (5 families, 20.8%), and 10 test queries (5 families, 20.8%).
The splits contain 200, 74, and 76 explicitly judged goal-course pairs. These are
AI-authored content judgments, not independent expert truth. Negative training
examples are explicitly selected unrelated courses, never all unjudged records.
There are no grade-1 examples in this small training set; targets use grades 0, 2
and 3, divided by 3. The relevance pool remains incomplete.

All ranking comparisons use the same 131 ECE/COMPSCI candidates, exact completed
exclusions, title-inclusive texts, and no term bonus. Neither prerequisite status
nor requirement mapping is an input feature. The model cannot learn degree rules.
Data files and the predeclared experiment plan are hashed and frozen. The training
module opens only train.json and validation.json. The test evaluator ran after
checkpoint selection and refuses to overwrite the saved test output. No weights
or hyperparameters were changed after inspecting the new test results.

## Custom model and actual training

Inputs are semantic cosine, TF-IDF cosine, goal-word coverage in the title,
goal-word coverage in the description, lexical rank percentile, and semantic rank
percentile. A StandardScaler is fitted only to explicitly labeled training rows.
The feedforward network has two ReLU hidden layers and one output logit. A sigmoid
yields a bounded relevance score for display/ranking, not a calibrated relevance
probability and never an enrollment-eligibility probability.

Training uses PyTorch, minibatches of 64 with seeded shuffling, BCEWithLogitsLoss
on graded targets, AdamW, gradient clipping, a maximum of 150 epochs, and patience
25. Three predeclared configurations vary widths, learning rate, dropout and weight
decay. Epoch/configuration selection maximizes validation nDCG@5, with lower
validation loss as a tie-breaker. This is a small validation search, not an
exhaustive optimization study. The selected model is exported both as a PyTorch
checkpoint and NumPy weights; a numerical parity check passed.

| Configuration | Hidden widths | Learning rate | Dropout | Weight decay | Best epoch | Validation nDCG@5 |
|---|---|---:|---:|---:|---:|---:|
| small | [8, 4] | 0.01 | 0.0 | 0.0 | 65 | 0.828 |
| medium | [16, 8] | 0.003 | 0.1 | 0.001 | 24 | 0.823 |
| wide | [32, 16] | 0.001 | 0.2 | 0.01 | 41 | 0.797 |

Selected: **small**, 6 → 8 → 4 → 1, **97 parameters**, best epoch 65. Selection was validation-only.

![Actual training and validation curves](assets/reranker-training.png)

## Actual comparisons

| Split | Method | P@5 | Recall@5 | nDCG@5 | Warm mean ms |
|---|---|---:|---:|---:|---:|
| validation | lexical | 0.440 | 0.520 | 0.715 | 0.37 |
| validation | semantic | 0.520 | 0.618 | 0.763 | 5.96 |
| validation | hybrid | 0.480 | 0.557 | 0.778 | 5.86 |
| validation | neural | 0.580 | 0.672 | 0.828 | 7.73 |
| test | lexical | 0.500 | 0.545 | 0.615 | 0.33 |
| test | semantic | 0.640 | 0.695 | 0.779 | 5.92 |
| test | hybrid | 0.580 | 0.640 | 0.722 | 5.91 |
| test | neural | 0.640 | 0.695 | 0.810 | 7.63 |

![Held-out comparison](assets/reranker-comparison.png)

Neural minus semantic test nDCG is **+0.031**. P@5
and Recall@5 are the same for these methods, so the measured advantage is ordering
within the incomplete label pool rather than greater coverage. No significance
test or student-outcome study was performed. Ten queries are only five independent
intent families, and AI labels can favor obvious lexical/semantic signals.

Warm times include query encoding and scoring after an untimed warm-up, with three
raw repetitions per goal/method. They exclude HTTP/browser rendering, model download,
and optional API calls. The v1 cold benchmark has not been relabeled as a v2 neural
cold benchmark.

## Human audit status

An actual student audit reviewed 24 training/validation pairs, with 21 exact grade agreements. This is a limited non-expert audit, not validation of the entire dataset or test set. Original frozen experiment results remain unchanged. See data/reranker/human_audit.json.

## Limitations and failures

The new set focuses on supported topical retrieval; the original ambiguous and
unsupported stress queries remain in v1. This model does not add an abstention
mechanism. An irrelevant or unsupported goal can still receive plausible-looking
courses. Scores remain sensitive to source wording, incomplete judgments, and
correlated/cross-listed descriptions. Long-text encoder truncation remains.
Only a tiny network was trained, on a tiny non-expert dataset; do not describe
this as large-scale training or production personalization.

The first evaluation attempt stopped during the neural validation pass because
source files were edited between module imports; the process held an older
Retriever class without a newly added attribute. The test loop had not started.
The clean restart completed evaluation without any weight/configuration change.
This is a runtime integration fix, not an evaluation-driven model improvement.

## Reproduction and artifacts

- Dataset: data/reranker/{train,validation,test}.json and manifest.json.
- Predeclared plan: data/reranker/experiment_plan.json.
- Training: python -m src.train_reranker; refuses to overwrite a selected run.
- Evaluation: python -m src.evaluate_reranker; refuses to overwrite test results.
- Checkpoints, per-epoch histories, selected config and raw rankings: data/reranker/experiments/.
- Portable inference model and checksums: models/reranker/.
- Figures/report only: python -m src.report_reranker (does not refit or retune).
- New model is optional in How it works; the established hybrid default is preserved.
- Fresh reproduction without overwriting artifacts: python -m src.train_reranker --run-dir tmp/reproduction-new --model-dir tmp/model-new.
- Evaluation of a separately versioned run: python -m src.evaluate_reranker --run-dir tmp/reproduction-new --model-dir tmp/model-new. This creates another test evaluation; do not use it to retune.
- A train-only reproduction check matched the selected configuration, epoch, validation metrics, and exported NumPy arrays exactly on this machine. It was a determinism check, not a new improvement iteration.

For an intentional new experiment, use a new versioned data/output directory
and document the new protocol. Do not delete the result guards to tune against
the existing held-out test.
