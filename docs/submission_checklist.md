# Submission checklist

## Completed by the agent

- [x] Inspected actual CSV and extracted both PDFs; visually inspected selected rule pages.
- [x] Built reproducible ingestion, source provenance, separate rules and records.
- [x] Implemented lexical, CPU semantic and hybrid retrieval with local model setup.
- [x] Built profile, recommendations, evidence, shortlist and comparison code.
- [x] Saved fixed development/test labels, raw experiments, configurations and results.
- [x] Compared lexical contribution and title inclusion independently.
- [x] Ran 13 passing regression tests, actual local HTTP smoke checks and a client DOM-emulation flow test.
- [x] Prepared setup, attribution, source coverage, evaluation and scripts.

## Do before recording/submitting

- [ ] Follow SETUP.md's manual browser smoke check, including persistence and narrow layout.
- [ ] Review catalog relevance judgments and source-backed rules; record actual review/changes.
- [x] Read the actual syllabus/handout and prepare a conservative rubric mapping in docs/rubric_review.md.
- [ ] Review that mapping personally and fill the Canvas self-assessment template with evidence and reflection.
- [ ] Record 3–5 minute demo and 5–10 minute technical explanation.
- [ ] Replace all video placeholders in README.md and videos/README.md with accessible links.
- [ ] Verify video link permissions and that the instructor can open them.
- [ ] Decide whether deployment is needed/time permits; no deployed-app credit is currently claimed.
- [ ] Review source redistribution permissions before publishing raw catalog/PDFs publicly.
- [ ] Keep .env, keys, virtual environment, model cache and large weights out of Git.
- [ ] Check a clean install (README/SETUP), or include reproducibility notes for your evaluator.
- [ ] Confirm results in final submission still match saved experiment artifacts.

API explanations are optional and untested against a real API. Do not spend the
remaining video time obtaining credentials just to claim an unrun experiment.
If you enable them later, run the three development prompt designs and review
actual outcomes rather than copying a hypothetical comparison.

- [ ] Create the required publicly accessible GitHub/GitLab repository (this folder is not yet a Git repository).
- [ ] Store both videos in videos/ and submit the repository link plus self-assessment on Gradescope.

## Supervised extension completed

- [x] Constructed and froze 48 goal queries/24 groups with 350 explicit judged pairs.
- [x] Trained three small networks and selected using validation only.
- [x] Saved checkpoint, NumPy export, curves, per-epoch history and held-out results.
- [x] Integrated the scorer as an optional method; kept original methods/results.
- [x] Ran 20 regression tests plus client DOM tests.
- [x] Prepared 24-pair student audit form and an import workflow.
- [x] Prepared Docker and Hugging Face files only; no deployment claimed.
- [x] Imported the actual 24-pair student audit and documented its three disagreements separately from frozen results.
- [ ] Complete identity, repository, reflection and final reviewed claims in the editable DOCX.
