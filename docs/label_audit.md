# Student audit of relevance judgments

Vriddhi Goenka reviewed all 24 supplied training/validation pairs, with no skipped
or uncertain judgments. **21/24 grades agreed exactly (87.5%); three grades
changed.** This is a limited, non-expert student audit of a selected subset, not
independent validation of the whole dataset or held-out test. It does not measure
model accuracy. The form exposed the original AI grade after a choice was made,
so the audit should not be characterized as a fully blinded expert study.

The reviewed subset spans eight intent goals: five training goals (15 pairs) and
three validation goals (nine pairs). No test labels were in the review packet.

| Goal family | Course | AI grade | Reviewed grade |
|---|---|---:|---:|
| feedback-control | ECE 280L | 2 | 1 |
| signal-processing | ECE 280L | 2 | 3 |
| networks | COMPSCI 310 | 2 | 1 |

The changes illustrate that relevance depends on the specific goal. ECE 280L was
downgraded from supporting to tangential for feedback control, but upgraded from
supporting to direct for signal filtering/frequency analysis. COMPSCI 310 was
downgraded from supporting to tangential for Internet routing/transport protocols.
All original reviewer comments are retained verbatim, including any wording
ambiguities; the structured reviewed grade is recorded without rewriting it.

## Provenance and experiment integrity

The original returned submission is saved as
`data/reranker/human_review_submission.json`. The validated import, attached
catalog evidence, reviewer identity/time, and source checksum are in
`data/reranker/human_audit.json`.

This audit has **not** overwritten training/validation/test labels, changed model
weights, selected another checkpoint, or recomputed the reported metrics. Those
results remain evaluations against the original AI-authored relevance pool. The
audit was conducted after fitting and evaluation and is reported separately.

Applying these corrections in a future training experiment should use a new
versioned dataset/run. Because validation results and the existing test have
already been inspected, a new independent holdout would be needed for a fresh
claim of generalization. Do not silently relabel and retune this frozen experiment.
