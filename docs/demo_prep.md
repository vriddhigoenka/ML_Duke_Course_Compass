# Demo preparation and practice questions

Read `project_walkthrough.md` for concepts and systems design, and
`rubric_review.md` for exact claims. This preparation is AI-authored. Practice
explaining it yourself rather than reading unfamiliar terms into a recording.

## Your opening pitch

“Duke Course Compass helps CS and ECE students turn interests into courses worth
exploring. It combines catalog keyword search with a pretrained language encoder,
shows evidence and preparation uncertainty, and keeps a shortlist for an advising
conversation. It is a discovery aid with partial requirement checks.”

## One reliable demo profile

The backend was rehearsed using this exact profile; the saved response is in
`demo_rehearsal.json`. This is not a claim that a browser rehearsal was performed.

| Field | Value |
|---|---|
| Major | CS |
| Matriculation year | 2026 |
| Completed | COMPSCI 201 |
| Goal | I want to learn supervised machine learning and build predictive models. |
| Interest chips | None, for this reproducible trace |
| Term | Any term |
| Method | Hybrid (initial default when model is ready) |

Actual rehearsed top five: COMPSCI 371, COMPSCI 372, ECE 386, COMPSCI 474,
COMPSCI 171CN. COMPSCI 371 shows **Appears satisfied** and a supported CS AI
option mapping for 2026. COMPSCI 372 shows **Needs verification** because its
source conditions have not been encoded as a full rule, even though the source
description includes a prerequisite. This is intentional conservative coverage,
not a statement that the student is missing COMPSCI 201. ECE 386 has no inferred
CS requirement match; similar descriptions do not establish equivalence.

If an interest chip, goal wording, method, or completed list differs, rankings can
change. Explain what is actually displayed rather than forcing the expected list.

## Nontechnical demo: 4-minute run of show

| Time | Screen/action | What to communicate |
|---|---|---|
| 0:00–0:25 | Branded landing/workspace | The student question and why search alone can be cumbersome |
| 0:25–1:05 | Enter the profile above; find courses | Recommendations follow the student's learning goal and exclude completed courses |
| 1:05–1:55 | Open COMPSCI 371 evidence; show another unknown status | Real catalog evidence, typical offerings, and limited prerequisite coverage |
| 1:55–2:40 | Save COMPSCI 371 and 372; shortlist; compare | Make discovery actionable; compare content and current-profile preparation |
| 2:40–3:10 | Reload; then switch year to 2024 and rerun | Persistence; content discovery still works while unsupported CS cohort mappings disable |
| 3:10–3:40 | How it works/evaluation table | Tested lexical, semantic and hybrid; semantic did best on the limited held-out pool |
| 3:40–4:00 | Final screen | Verify with advisor; no full audit or deployment claim |

Use plain phrases: “matching meanings” instead of “dense embedding inference,”
“catalog evidence” instead of “grounded generation,” and “checks need review”
instead of “three-valued prerequisite logic.” Do not show code in this video.

## Technical walkthrough: 8-minute run of show

| Time | Show | Explain |
|---|---|---|
| 0:00–0:40 | Architecture diagram in `project_walkthrough.md` | Offline preparation vs online requests; retrieval separate from rules |
| 0:40–1:30 | `src/ingest.py`, one course record and one rule | Exact suffixes, row/page provenance, 131 candidates vs 367 supporting records |
| 1:30–2:20 | TF-IDF code | Baseline, term/document frequencies, normalized sparse cosine score |
| 2:20–3:25 | Encoder config and `encode` calls | Tokens, attention, six layers, mean pooling, 384 dimensions, frozen inference |
| 3:25–4:00 | RRF code | Rank fusion, k=60, equal weights; not calibrated probabilities |
| 4:00–4:40 | `rules.py` and explanation selector | Source-backed AND/OR, cohort gates, default deterministic evidence, optional API unrun |
| 4:40–5:55 | Evaluation config/summary table | Fixed dev/test query split, three metrics, two independent factors, incomplete AI labels |
| 5:55–6:45 | Failure figure and specific raw rankings | Unsupported requests, ambiguity, duplicates, semantic beating hybrid; why failures occur |
| 6:45–7:15 | Timing output and tests | Cold vs warm scope, 13 core tests, HTTP plus DOM-emulation checks, browser QA limit |
| 7:15–8:00 | Attribution and design tradeoffs | Actual AI assistance, what was debugged, local/CPU choice, limitations and next step |

Do not use the eight-minute slot to scroll through every source file. Trace one
request, open the functions that execute it, and explain why they exist. The model
mechanism section is necessary for the handout's understanding item; merely saying
“I used MiniLM” does not fulfill it. Explain your actual human review separately
from work performed by Codex.

## Questions you should be able to answer without notes

**Where is the ML in your project?**

The pretrained encoder turns text into learned semantic features. The system
ranks courses by those features and compares against a classical TF-IDF baseline.
Hybrid fusion and evaluation test how that representation helps this retrieval task.
Prerequisite and requirement checks are deterministic software logic.

**What did you train?**

The MiniLM encoder remains frozen, but I trained a separate 97-parameter
relevance network on 200 explicitly judged training pairs. The TF-IDF vectorizer
fits corpus statistics. Configuration selection used validation data; the new
test set was evaluated after selection. See reranker_walkthrough.md.

**How does attention help?**

Each token can incorporate information from other tokens. A phrase's contextual
representation depends on its surrounding words. Attention weights mix value
vectors using query/key compatibility. That runs inside the encoder; the final
course representation is pooled and normalized, not a bag of attention weights.

**What is a sentence embedding, and what does 384 mean?**

It is a fixed-length learned text representation. This model emits 384 features.
They are not 384 manually named interests. Normalization puts vectors on a unit
sphere so dot products give cosine similarity.

**Why not just use ChatGPT?**

The supplied catalog is small and evidence matters. A local encoder plus exact
records can rank courses without credentials or generating academic facts. The
optional API can select an existing quote, but is not required or empirically
validated here. This is a dependency/cost/privacy decision, not a measured claim
that ChatGPT would be worse.

**Why hybrid if semantic scored higher on test?**

Hybrid was a reasonable a-priori choice to combine exact terms with meaning.
It performed best on development nDCG but not test. I report both outcomes and
did not retune against test. The optional method selector exposes alternatives.

**Why use RRF instead of averaging cosine scores?**

The two score distributions have different calibration. RRF combines relative
ordering. The constant 60 controls how strongly rank differences affect the sum.
It is fixed, not learned from the test set.

**Why no vector database?**

131 courses × 384 dimensions is only about 50,000 floats. Exact matrix scoring
is sufficient for this scale; neural query encoding dominates the measured warm
latency. A database is a future scale choice, not necessary complexity today.

**Is this a degree audit or an enrollment eligibility tool?**

It is discovery with partial evidence checks. The catalog lacks credits and
curricular codes, and PDFs have cohort and suffix ambiguities. Unknowns stay
unknown. There is no verified total-degree denominator or graduation percentage.

**What makes your evaluation credible, and what weakens it?**

Credible elements are fixed dev/test goals, the same candidates/exclusions for
all methods, explicit metric definitions, raw outputs and controlled ablations.
Weaknesses include just ten goals, AI-authored incomplete labels, correlated
course descriptions and no independent human or student-outcome validation.

**What is your clearest failure?**

“Guarantee me an easy A and a paid internship with no homework” returns courses
without supporting that goal. Ranking always finds similarities; it has no
evaluated abstention mechanism. The ambiguous-building goal also scores poorly
under the limited labels. Evidence display does not solve unsupported intent.

**Are you using RAG or LLM explanations?**

Default output is retrieval plus deterministic evidence extraction. Optional
structured API quote selection is implemented, but no live API experiment ran.
Do not claim an evaluated generative RAG advisor or the rubric's custom RAG item.

**What did AI generate, and what did you do?**

“Codex generated the implementation, experiment scripts, labels and documentation
from my requirements; this is disclosed. [Describe only the code/source checks,
rehearsal, interpretation and changes you actually performed.] I remain responsible
for what I submit.” Do not fill the bracket with invented review experience.

**What would you do with another day?**

Have a Duke student/advisor review labels and cohort mappings, test unsupported
intent handling on a fresh set, verify the interface in a real browser, and then
consider deployment. Keep new experiments separate from the already inspected
test set. A larger generative model is not automatically the next best step.

## Fast rehearsal plan

1. Spend 10 minutes tracing `server.recommend` into `Retriever.rank`, then rules
   and explanations. Identify which outputs come from ML and which come from code.
2. Spend 10 minutes explaining attention → pooling → cosine aloud and answering
   “what did you train?” and “why did hybrid lose?” without reading the guide.
3. Spend 5 minutes doing the visible profile/save/compare/reload/cohort flow.
4. Record the product demo in one 3–5-minute take. Keep the technical video separate.
5. Record the technical walkthrough using code tabs prepared in advance, then
   check the durations/audio and replace the video placeholders.

Before recording, make sure the app loads its actual logo, model status is ready,
browser zoom makes text legible, notifications are hidden, and no credentials or
unrelated personal files are visible. Do not run a model download while recording.

## Submission actions after recording

- Store the two videos in `videos/` and add direct README links as required.
- Fill the actual Canvas self-assessment template from the reviewed candidate list;
  include at most 15 ML selections and evidence pointers.
- Write your actual personal reflection: a concept you now understand, a decision
  you checked or changed, an unexpected result, and the limitation you would tackle
  next. A prepared prompt is not a completed reflection.
- Create the publicly accessible GitHub/GitLab repository, verify access, and
  submit the repository link plus self-assessment to Gradescope. None of those
  publication/submission actions have been performed by the agent.

## Updated neural contribution to include in recordings

The earlier timing table describes the original retrieval system. The current
technical video should also include the separate learned scorer: train/validation/
test groups, six features, 6→8→4→1 network, BCE/backpropagation/AdamW, three actual
configurations, epoch-65 checkpoint, and training curves. Use
`docs/technical_walkthrough_script.md` for the updated eight-minute schedule.
Show v2 neural nDCG .810 versus v2 semantic .779; do not compare across query sets.
The selected small model does not use dropout/weight decay. Public deployment
remains undone; the user requested files only.
