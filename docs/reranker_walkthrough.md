# Explain the trained relevance network

The application now has two different neural roles. MiniLM is a pretrained,
frozen text encoder that creates semantic similarity features. The new relevance
network is a small custom model trained from scratch on goal-course judgments.
Do not say that MiniLM was fine-tuned.

The new network consumes six numerical signals: semantic cosine, TF-IDF cosine,
coverage of goal terms in the title, coverage in the description, lexical rank
percentile, and semantic rank percentile. A scaler fitted only to 200 judged
training pairs standardizes these values. The selected architecture is six inputs,
eight ReLU hidden units, four ReLU hidden units, and one logit: 97 parameters.
A sigmoid is used at inference to produce a base bounded relevance score. A term
preference can subsequently apply a 2% bonus, so the final ranking score is not a
calibrated probability. It says nothing about eligibility or degree credit.

During training a forward pass produces logits. BCEWithLogitsLoss compares those
logits to catalog relevance grades divided by three. Backpropagation computes
parameter gradients; AdamW updates the network weights in seeded minibatches of
64. MiniLM is outside this optimization loop. Three configurations tested hidden
widths 8/4, 16/8 and 32/16 with different learning rates, dropout and weight decay.
The smaller selected model had no dropout or weight decay; do not claim that it
uses those just because other tested configurations did.

The split is by whole intent family, keeping two paraphrases together. There are
28 training, 10 validation and 10 test goals, from 14/5/5 distinct families. The
training script never opens test.json. Configuration and epoch selection use
validation nDCG, with validation loss breaking ties. The chosen checkpoint came
from epoch 65; training stopped after 90 epochs with patience 25. The other models
ran 49 and 66 epochs. Inspect the real curves rather than expecting monotonic
validation ranking metrics: nDCG changes when discrete ranking positions change.

On the fresh v2 held-out set, neural nDCG was .810 versus semantic .779, hybrid
.722 and lexical .615. Neural and semantic both had P@5 .640 and relative-pool
Recall@5 .695. Explain this as a limited ordering gain, not greater coverage or a
student-outcome improvement. The ten queries are only five independent families.
Labels are AI-authored and incomplete; a small student audit is tracked separately.
V1 and v2 query sets differ, so comparing .810 directly to v1 .748 is invalid as a
controlled improvement claim.

To show the contribution in the technical demo, open these files in this order:

1. data/reranker/manifest.json: group split counts and immutable hashes.
2. src/reranker.py: six-signal features and portable inference.
3. src/train_reranker.py: RelevanceNetwork, minibatches, loss/backpropagation,
   validation selection and checkpoint export.
4. data/reranker/experiments/selection.json: the three actual configurations.
5. docs/assets/reranker-training.png: actual per-epoch curves.
6. docs/training_results.md: protocol, results, scope and limitations.
7. How it works in the app: select the trained scorer, return to exploration,
   and rerun the same profile. Requirement rules remain separate.

A useful spoken explanation is: “I started with fixed retrieval methods, then
trained a separate small network to combine their relevance signals. I selected
its configuration on validation data and evaluated it once on fresh held-out
intent families. The learned model slightly improved ordering on this limited
label pool. The pretrained encoder never changed.”
