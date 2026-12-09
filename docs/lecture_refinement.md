# Refinements grounded in the course lectures

The project ranks courses by relevance to a student's goal. Its numerical
predictor sees six engineered signals, not raw course text: semantic similarity,
TF-IDF similarity, title/description word coverage, and the two rank percentiles.
MiniLM supplies frozen text embeddings. Explicit rules supply academic checks.

## A simpler learned comparator

Lecture 04, page 15, emphasizes the risk of overfitting with small datasets and
the value of simpler models for a few tabular features. That makes a linear
comparison appropriate for the 200 labeled training pairs in this project.

`RelevanceNetwork(hidden=[], dropout=0)` now also serves as a linear-logit
comparator: six weights plus one bias, or seven parameters. With standardized
features z, its score is sigmoid(w dot z + b). This connects the linear model
and sigmoid/cross-entropy concepts in Lectures 02 and 03. Because its training
targets are relevance grades divided by three, it is a logistic-style relevance
scorer with soft targets, not conventional hard-label logistic classification.
Its bounded outputs are not calibrated probabilities of student success.

The fixed plan is `data/reranker/lecture_baseline_plan.json`. The comparator uses
the same six features, frozen labels, train-only scaling, seed, batch size,
AdamW learning rate, and stopping rule as the original small MLP. Each model has
its own initialization and selected epoch. No additional search was performed.

| Model | Parameters | Selected epoch | Validation nDCG@5 | Validation BCE |
|---|---:|---:|---:|---:|
| Linear relevance scorer | 7 | 41 | 0.795802 | 0.336533 |
| Original selected MLP | 97 | 65 | 0.827758 | 0.326321 |

These saved values come from `data/reranker/lecture_baseline/comparison.json` and
the corresponding selection files. The linear run was added after the original
test report existed. It reads training and validation labels only. This is a
development diagnostic, not a fresh unbiased test comparison, proof that
nonlinearity caused an improvement, or evidence of statistical significance.
The original application model and default hybrid mode remain unchanged.

## Training and inference refinements

Lecture 05, page 13, motivates feature standardization. Scaling was already
fitted on explicit training pairs only; it is still reused for validation and
inference. The model loader now verifies the saved feature order, encoder
identity/revision, scaler dimensions and positive finite scales, and network
dimensions/finite parameters. Inference rejects malformed or non-finite inputs
and outputs instead of returning a meaningless ranking.

Lectures 03 and 04 connect sigmoid outputs with cross entropy. The trainer keeps
`BCEWithLogitsLoss`, which combines these operations stably. The code now explains
why sigmoid must not be applied before that loss and why graded targets differ
from binary classes. Tests check the linear model's gradient against the
analytical `(sigmoid(logit) - target) * input` expression and check extreme-logit
loss stability. These are mathematical tests, not accuracy measurements.

Lecture 05 covers minibatches, backpropagation, Adam, dropout and early stopping.
The existing batch/shuffle, optimizer and checkpoint-selection behavior is
preserved. Training now aborts on non-finite loss/gradients/validation results.
Source comments distinguish training mode from evaluation mode and emphasize
restoring the best validation checkpoint. The selected original model uses no
dropout or weight decay; those were tested in other configurations.

New experiments must provide both output directories. A custom plan requires
separate outputs, and any nonempty output directory is rejected. This also
protects partially completed runs. Previously, providing a new run directory
without a new model directory could have targeted the application's model.

Judgment preparation now rejects duplicate course labels, missing/invalid
grades, and judgments outside the eligible candidate pool rather than silently
dropping them. Missing labels remain unknown and are not training negatives.

## How the lecture sequence maps to this project

| Lecture | Connection and scope |
|---|---|
| 01 What Is ML | Generalization, capacity and overfitting motivate grouped splits and validation. |
| 02 Linear Models | The new seven-parameter comparator learns a linear combination of standardized signals; it does not use ordinary least squares. |
| 03 Logistic Regression | Sigmoid, cross entropy and gradient-based learning connect directly to the soft-target linear comparator. |
| 04 Neural Networks | The selected 6 → 8 → 4 → 1 ReLU MLP learns nonlinear combinations; the simpler comparator checks whether extra capacity helps on validation. |
| 05 Training Networks | Train-only scaling, seeded minibatches, backpropagation, AdamW, early stopping and inference mode. |
| 06 Convolutional Networks | Not used: the inputs do not have an image grid requiring spatial filters. |
| 08 Transformer | MiniLM uses transformer attention to produce contextual text representations. Its weights are frozen. |
| 09 Language Models | Text tokenization and contextual representations are relevant; the core app does not generate text autoregressively. |
| 10 Fine Tuning | Reusing a pretrained encoder is relevant; no MiniLM fine-tuning, LoRA, quantization, or decoder KV caching is implemented. Cached course embeddings are a different mechanism. |
| 11 In Context Learning | The default app does not use few-shot prompting or a conversational model. The optional quote-selection API has not been evaluated live. |
| 12 Vision Transformers | Not used: this is a text-retrieval task. |
| 13 Diffusion | Not used: the app does not generate images or learn a denoising process. |
| 14 Guided Diffusion | Not used: no diffusion model or guidance process. |
| 15 Intro Reinforcement Learning | Not used: no interaction environment with a reward objective. |
| 16 Value Based RL | Not used: no learned Q-function, Bellman updates, or exploration policy. |
| 17 Policy Based RL | Not used: no policy-gradient or actor-critic training. |

Career presets, prerequisite rules, catalog quote selection and shortlist storage
are useful software components; none makes the system an RL agent or a generative
language model. Model scores measure relevance, not eligibility or hiring odds.

## Reproduction and checks

To run the fixed linear plan again, choose fresh empty directories:

```bash
python -m src.train_reranker \
  --plan-file data/reranker/lecture_baseline_plan.json \
  --run-dir tmp/linear-new-run \
  --model-dir tmp/linear-new-model
```

The completed run is under `data/reranker/lecture_baseline/` and its exported
weights under `models/lecture_baseline/`. `python -m src.report_lecture_baseline`
regenerates the comparison from saved selections without reading test labels.
Do not run the held-out evaluator to tune this new comparator. A future unbiased
comparison needs separately collected, independently judged goals.

Run `python -m unittest discover -s tests -p 'test_*.py'` for the regression suite.
The source PDFs remain private local references and are not copied into the
application or submission package. Changes were generated and executed by Codex;
see `ATTRIBUTION.md`.
