Historical rubric discussion: the current claim selection is in docs/self_assessment.md. The lists below describe earlier snapshots and are not the current checked claims.

Current completed form: docs/Duke_Course_Compass_Self_Assessment.docx. The revised claim mapping in docs/self_assessment.md supersedes the earlier 60-point selection below: 15 completed claims, 70 proposed ML points, with gradient clipping occupying the fifteenth slot. Videos and submission remain pending.

# Rubric review against actual project evidence

Source: the user-supplied **Final Project Handout – Intro to Applied ML – Dashboard**,
16-page PDF in `docs/references/`. Printed December 4, 2026. This review replaces
the earlier provisional assessment made before the handout was available.

## Rules that control the assessment

- Handout p. 7: project is out of 100; caps are Machine Learning 73, Following
  Directions 15, and Cohesion/Motivation 15. Their maximum sum is 103, allowing
  up to 103% as the handout explicitly explains.
- P. 8: select **up to 15 ML items**. Only the first 15 are graded if more are
  listed. Stackable add-ons each occupy a selection. Directions/cohesion have no
  selection limit.
- P. 8: **one distinct piece of work, one item**. Do not turn one encoder into
  sentence-embedding, transformer-inference, and feature-engineering claims, or
  one experiment into several overlapping analysis claims.
- Pp. 6–7: Used, Modified/Adapted and Developed are different engagement levels.
  This project **uses** MiniLM; it has not fine-tuned the encoder or developed its
  architecture. The code implements a custom retrieval application around it.
- P. 8: submit the self-assessment separately on Gradescope using the supplied
  template. An unchanged local copy is `references/self_assessment_template.docx`.
  `docs/self_assessment.md` is a preparation draft, not a submitted form.
- Syllabus p. 4 and handout pp. 4–5 permit agentic AI for this final project, with
  explicit attribution and responsibility. Homework-specific restrictions are not
  the final-project policy.

## Conservative candidate ML selections

The values below are the rubric's face values, **not awarded points**. Review the
implementation and evidence yourself before claiming any item. The original ten
candidate items totaled **47 nominal points**; the supervised extension adds
three implemented candidates (5+3+5), giving **60 nominal points across 13 selections**, below the 73-point cap. No assumption
of full ML credit, an A, or any overall grade is justified by merely having an app.

| # | Rubric item (shortened faithfully) | Pts | Page | Distinct evidence / status |
|---:|---|---:|---:|---|
| 1 | Modular code with reusable functions/classes | 3 | 9 | `src/ingest.py`, `retrieval.py`, `rules.py`, `server.py`: separate responsibilities; implemented |
| 2 | Created a baseline for comparison | 3 | 9 | TF-IDF baseline construction and lexical runs in `src/retrieval.py`; implemented and run |
| 3 | Basic preprocessing appropriate to modality | 3 | 9 | `src/ingest.py`: schema check, string catalog IDs, supporting-subject selection, exact row provenance; implemented; text tokenization delegated to libraries |
| 4 | Sentence embeddings for semantic similarity/retrieval | 5 | 11 | MiniLM 384-dimensional vectors and cosine ranking; cached and actually executed |
| 5 | Measured/reported inference time or efficiency | 3 | 13 | Dedicated cold process timer, warm-call instrumentation and raw `latencies_ms`; run |
| 6 | At least three appropriate task metrics | 3 | 13 | Implementations of P@5, relative-pool Recall@5 and nDCG@5 in `src/evaluate.py`; known-fixture test |
| 7 | Error analysis with visualization and failure discussion | 7 | 13 | `docs/evaluation.md`, `docs/assets/failure-analysis.png`, `failure_plot_data.json`; existing saved per-query results visualized; limited AI labels disclosed |
| 8 | Ablation varying at least two independent design choices | 7 | 13 | Lexical contribution on/off × title inclusion on/off, fixed pool/exclusions; saved configuration table and raw outputs |
| 9 | Substantive AI-tool development account in ATTRIBUTION | 3 | 14 | `ATTRIBUTION.md`: generation scope, actual candidate-filter/extraction/comparison fixes and honest human-review status |
| 10 | Completed individually without a partner | 10 | 14 | User reports solo work; AI assistance disclosed, no human partner claimed |
| 11 | Defined and trained a custom neural network architecture | 5 | 10 | src/train_reranker.py: RelevanceNetwork; selected 97-parameter network, actual checkpoint and curves |
| 12 | Proper train/validation/test split with documented ratios | 3 | 9 | data/reranker/manifest.json: 28/10/10 queries in disjoint intent-family groups; train-only scaler |
| 13 | Systematic hyperparameter tuning using validation, at least three configurations | 5 | 9 | data/reranker/experiments/selection.json and histories.json; three predeclared configurations, validation-only selection |

The baseline is the implemented comparator, metrics are explicit scoring
functions, timing is separate instrumentation, and the ablation is the factorial
experimental design. Keep those distinctions clear. Do not additionally claim
the same comparison table as the “controlled comparison of approaches” item.
Do not claim the same failure discussion again as edge-case analysis and mixed
qualitative/quantitative analysis. If staff construe any rows as overlapping, use
the strongest specific item and remove the duplicate.

Attribution is mandatory regardless of points. If the one-work/one-item rule is
applied across categories, reserve the substantive AI account for ML item 9 and
do not add a second Following Directions point for the same account. Compliance
with the attribution requirement remains necessary.

## Demonstration-dependent or interpretation-dependent items

| Item | Pts | What remains |
|---|---:|---|
| Explain the pretrained model's architecture/mechanism in the technical video (p. 14) | 3 | **Pending recording and demonstrated understanding.** Explain tokens → six encoder layers/self-attention → mean pooling → normalized 384-D vector → cosine. A script alone is insufficient. |
| Document a technically justified choice between ML approaches (p. 14) | 3 | `docs/research_context.md` now documents frozen local inference vs fine-tuning/API dependence, with model size and actual timing evidence. Candidate only if staff accept this as distinct from the timing/ablation work; do not silently add overlapping credit. |

The video mechanism item is not yet earned. Adding it to the current 60-point
candidate list would yield 63. The separate technical-tradeoff candidate remains
interpretation-dependent; do not duplicate the same timing or ablation work. Adding unrelated techniques
to reach the cap would damage project cohesion. Within limited remaining time,
accurate demonstration and submission completion are more valuable than bluffing.

## Items you should not claim in the current build

| Tempting item | Why it is unsupported or overlapping |
|---|---|
| An additional split claim for v1 | V1 still has dev/test only. The new v2 supervised split supports exactly one split claim, listed above. |
| Frozen feature extractor with custom classifier head (5) | No classifier head exists; top-k similarity is retrieval. |
| Encoder fine-tuning / PEFT / SFT / RLHF | MiniLM was not updated. A separate small relevance network was trained; that supports the custom-network item, not encoder fine-tuning. |
| Transformer inference (3) in addition to sentence embeddings (5) | Same MiniLM inference; select the specific embedding item once. |
| Feature engineering (5) / normalization (3) for the same vectors | Avoid relabeling embedding/baseline work as separate contributions. |
| A tuning claim based only on v1 | V1 is an ablation, not tuning. The separate three-configuration v2 validation search now supports one tuning claim above. |
| Prompt engineering with three evaluated prompts (3) | Three designs exist, but real API outcomes were not run. |
| Meaningful live state-of-the-art API integration (5) | Optional code and mocked fallback tests do not prove actual API integration. |
| Custom RAG system (10) | Default output is deterministic evidence extraction; actual generative integration and two qualifying custom retrieval components have not been demonstrated. Hybrid retrieval alone does not fulfill this item. |
| Ensemble prediction (7) in addition to the same fusion ablation | RRF combines ranking approaches; avoid overlapping claims or assuming it meets a predictive ensemble item. |
| Real-time inference with latency constraints (7) | Fast measured averages alone do not establish a defined and enforced latency constraint or loaded-system SLO. Use the measured-timing item. |
| Toxicity guardrails using two techniques (7) | Source/ID validation is not a demonstrated toxicity system with impact evaluation. |
| Online learning or adaptive personalization (7) | Editing a goal reruns frozen retrieval; it does not update model parameters/policy from feedback. |
| Two evaluation-driven improvement iterations (5) | Ablations are comparisons, and code bug fixes are not two documented improving ML iterations. |
| Original catalog ownership | The Duke catalog was provided. The new 48-goal/350-pair supervised annotation dataset, provenance, frozen splits and audit workflow are separately constructed work. A 10-point original-dataset claim is now a possible instructor-dependent candidate if this engineering is deemed substantial; disclose AI authorship and the actual limited audit. It is not included in the conservative 60-point list. |
| Research reproduction / benchmark superiority / methodological novelty | No published benchmark was reproduced, no leaderboard entered, and RRF/embeddings are established methods. |
| Deployed functional ML web app (10) | A loopback server is not deployment. No public app URL or deployment evidence exists. |
| Production-grade deployment (10) | Local caching/error handling do not establish production deployment. |
| CNN, diffusion, vision-language, audio, RL, GPU training | Not present in this project. The logo is a UI asset, not an image ML component. |

## Following Directions: actual compliance and open work

P. 15 gives 3 points for compliant submitted self-assessment, 1 per applicable
documentation item, 2 per correct video, and 3 for reflection, capped at 15.

| Requirement | Current state |
|---|---|
| SETUP.md with reproducible steps | Present; actual local environment exercised; clean-machine reinstall not independently tested |
| ATTRIBUTION.md and source comments | Present, including substantive AI account and external sources |
| requirements.txt / environment.yml | requirements.txt present and pinned; optional plotting dependencies separated |
| README one-paragraph What it Does | Updated to a paragraph after reading syllabus |
| README Quick Start | Present |
| README direct video links | **Missing recordings/URLs; placeholders do not earn this item** |
| README Evaluation | Present with actual saved metrics and limitations |
| Individual Contributions | Not required for the user's solo project |
| Correct 3–5-minute demo, no code | **Not recorded** |
| Correct 5–10-minute technical walkthrough | **Not recorded** |
| Self-assessment in Canvas template, submitted on Gradescope | Template-derived editable draft prepared with 13 implemented candidate items; identity, repository, personal reflection and actual submission remain unfinished |
| Personal reflection in self-assessment | Prompts prepared; **user must write/verify actual experience** |

The syllabus also asks for a publicly accessible GitHub/GitLab repository and
videos stored in the repository. This directory is currently not even initialized
as a Git repository; no public remote has been created or submitted. Store the
recorded videos in `videos/` (use an appropriate Git LFS strategy for large files)
and link them as the course requires. A public repository and a deployed app are
different deliverables; neither has happened here.

## Cohesion and Motivation

P. 16 gives 3-point purpose/motivation items and 2-point technical-coherence items,
capped at 15. There is no need to add unrelated models.

| Criterion | Evidence / limit |
|---|---|
| One unified goal | Student course discovery, with supported evidence and uncertainty |
| Nontechnical demo communicates why it matters | Recording pending; use advising/exploration motivation rather than coding details |
| Meaningful problem tied to research/competition | `docs/research_context.md` connects Sentence-BERT and RRF; no claim to reproduce their benchmarks |
| Technical video shows components working together | Architecture and request trace prepared; recording pending |
| Problem → approach → solution → evaluation | README, walkthrough, saved experiments |
| Design decisions justified | Small local encoder, cached exact retrieval, RRF, independent rules, uncertainty |
| Metrics measure stated objective | Measure catalog-content relevance; do not claim degree correctness or improved student outcomes |
| No point-collecting components | One focused text-retrieval system; optional API must not be overstated |
| Clean codebase | Modular project; exclude local virtual environment, model caches, rendered references and obsolete debug files when publishing |

## What to do next

Rehearse with `demo_prep.md`, inspect the key source files, and run the manual
browser smoke check. Fill the actual Canvas template with only claims you can
defend, add your personal reflection, record both videos, create the required
public repository, and submit the repository link plus self-assessment according
to the course instructions. The Fall syllabus contains an apparent April deadline
carryover; confirm the actual deadline on Canvas rather than treating that date
as authoritative.

## Supervised extension status

The current conservative candidate list is 13 items / 60 nominal ML points,
not an awarded score. A recorded pretrained-model explanation could be item 14
(+3). Slot 15 should be chosen only for defensible distinct work: actual public
deployment (+10, currently absent) or, subject to instructor interpretation, the
new structured annotation dataset/curation pipeline (+10). The latter must not
be described as ownership of Duke's catalog or independent expert labeling.
A training-curve item (+3) is also evidenced by actual per-epoch plots and could
replace a less defensible 3-point candidate rather than exceed 15 selections.
No combination is a guarantee of full credit.

The user chose deployment files only; Docker was not available to build them.
Do not mark deployment complete. The template's reflection row says 2 points
while its heading and handout say 3; preserve the template and seek instructor
clarification rather than silently inventing the value.
