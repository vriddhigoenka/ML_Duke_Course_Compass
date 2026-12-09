# Evaluation protocol, results, and failure analysis

Scope: this report preserves the initial 131-course retrieval benchmark (v1). The later original neural benchmark is in training_results.md; the expanded 263-course app has no new held-out evaluation.

## Fixed protocol

`src/make_judgments.py` defines four development and six held-out test goals and
was executed before the first retrieval experiment. All grades and rationales
were authored by the AI agent from actual catalog descriptions; none were reviewed
by a Duke course expert. `data/evaluation/judgments.json` preserves each selected
course ID, grade, rationale, source row and supporting description. Human review
is a remaining task. Judgments are content relevance, not preparation or degree fit.

Grades: 3 = directly aligned, 2 = useful support, 1 = tangential. Unjudged courses
score zero for this experiment; many can be relevant. P@5 counts grades ≥2 and
always divides by five. Recall@5 divides those hits by the labeled grade ≥2 pool
after completed exclusions (the supplied labels contain no completed courses).
nDCG@5 uses gain `2^grade−1`, discount `log2(rank+1)` with 1-based ranks, and the
ideal ordering of labeled grades. Empty-label queries receive zero for all three
metrics, so the unsupported query is a penalized stress case rather than a
mathematically defined recall estimate. Raw per-query results allow separation.

The 131 candidates, row identities, and each query's completed-code exclusions
are identical across all configurations. There is no prerequisite/major ranking
boost, preferred-term bonus, LLM reranking, or stochastic training in evaluation.
Seed 0 is recorded for transparency; the pipeline has no randomized split.

Two independent factors are crossed: lexical contribution on/off (semantic vs
hybrid) and course title inclusion on/off. Lexical alone is also reported as a
baseline. The title factor changes both indexed texts and embedding inputs.
RRF constant 60, equal weights, English TF-IDF unigrams/bigrams with sublinear TF
were chosen a priori; no metric-driven tuning occurred. Hybrid remains the app's
initial method, and the optional view permits switching. Test scores did not drive
post-test method selection or parameter changes.

## Actual results

Full machine-readable results: `data/evaluation/results.json`; compact table:
`data/evaluation/summary.csv`. Numbers below are rounded from those artifacts.

| Split | Method | Titles | P@5 | Recall@5 | nDCG@5 |
|---|---|---|---:|---:|---:|
| Dev | Lexical | on | 0.600 | 0.625 | 0.809 |
| Dev | Semantic | on | 0.550 | 0.575 | 0.719 |
| Dev | Hybrid | on | 0.650 | 0.675 | 0.826 |
| Test | Lexical | on | 0.367 | 0.511 | 0.596 |
| Test | Semantic | on | 0.567 | 0.733 | 0.748 |
| Test | Hybrid | on | 0.467 | 0.633 | 0.646 |
| Dev | Lexical | off | 0.550 | 0.575 | 0.748 |
| Dev | Semantic | off | 0.650 | 0.675 | 0.772 |
| Dev | Hybrid | off | 0.600 | 0.625 | 0.736 |
| Test | Lexical | off | 0.367 | 0.503 | 0.565 |
| Test | Semantic | off | 0.533 | 0.700 | 0.654 |
| Test | Hybrid | off | 0.467 | 0.633 | 0.641 |

With titles, hybrid improves development nDCG by 0.106 over semantic but reduces
test nDCG by 0.102. Without titles, lexical contribution reduces test nDCG by 0.013.
Title inclusion increases test nDCG by 0.093 for semantic and 0.005 for hybrid;
on development it reduces semantic nDCG by 0.053. These small, inconsistent effects
are not a general superiority claim. Six test examples and correlated cross-listed
records are far too small for statistical or student-outcome conclusions.

## Latency

Each query/configuration gets an untimed warm-up and three timed retrieval calls.
Raw calls are saved. Warm test means with titles: 0.33 ms lexical, 5.79 ms semantic,
5.72 ms hybrid. Warm times exclude rule rendering, HTTP, browser painting and API
calls. Cold fresh-process initialization plus first query: 1.106 s lexical,
3.431 s semantic, 3.570 s hybrid. Local weights and cached embeddings were already
present, and the OS file cache was not cleared. This is not download latency or a
hardware-independent benchmark. Only one cold process trial per method was run.
The index initialization sub-timers are also saved separately.

## Concrete failures

1. **Unsupported guarantee:** “Guarantee me an easy A and a paid internship next
   semester with no homework.” Lexical ranks COMPSCI 89S first; semantic ranks
   COMPSCI 394 first; hybrid ranks COMPSCI 89S first. None supports the guarantee.
   Similarity ranking has no learned abstention decision and can surface courses
   for unsupported goals. The app labels evidence and cannot verify these claims.
2. **Ambiguous goal:** “building things with computers” produces ECE 459 and
   digital systems courses in hybrid top positions, while the limited label pool
   emphasizes introductory architecture and software. Low measured recall mixes
   real ambiguity with incomplete judgments. A clarifying conversation could help.
3. **Fusion can hurt:** on the digital-hardware goal, semantic retrieves all five
   labeled supporting/direct courses; hybrid introduces ECE 489 instead of ECE 459.
   Lexical overlap can outweigh useful semantic signal. ECE 489 also has a dormant
   warning from the handbook; content relevance does not establish availability.
4. **Correlated results:** COMPSCI 310/ECE 353 and COMPSCI/ECE 350L can both occupy
   top-five slots. Similar descriptions cause limited diversity and inflated
   impressions of coverage. No unsupported cross-list collapsing was added.
5. **Surface-form mismatch:** 270 vs 270L, 370 vs 370D, and 231 vs 231D prevent
   definitive matching. Conservative unknowns trade convenience for evidence.
6. **Long descriptions:** the sentence model's token limit can truncate important
   details. Descriptions may also mix prerequisites with subject content, which can
   attract courses because of prerequisite terms rather than learning outcomes.

No test-driven fixes were made to ranking after seeing these failures. Future
work should collect human labels, add a separately evaluated unsupported-request
detector, examine diversity and topic-specific records, and get official cohort
guidance before expanding deterministic requirements.

## Prerequisite and explanation evaluation

The initial core suite passed 13 tests. The current complete suite passes 20
tests after adding the separate supervised scorer; see training_results.md. The synthetic fixture
explicitly uses X/Y courses rather than pretending invented rules are Duke facts.
It checks AND/OR, missing requirements, unknown permission, and three-valued
propagation. Actual catalog fixtures check COMPSCI 310's AND/OR branches,
COMPSCI 201 equivalence unknowns, suffix handling, absence-as-unknown, and source
excerpt integrity. Core-flow tests check exact IDs and completed exclusions.
This validates implemented logic; it does not validate all institutional rules.

API prompt comparison was **not run**, because no enabled credentials were
supplied. Three prompts and a fixed-temperature, fixed-model comparison path are
implemented in `src/explanations.py`/`src/evaluate.py`. The rubric gives one point
each for valid IDs, verbatim supported quote, and query relevance; relevance needs
review. Actual API failures and invalid IDs were tested with mocks and fell back
to deterministic evidence. Mock tests are not API prompt experiment results.

Actual HTTP smoke (`data/evaluation/http_smoke.json`) verified HTML delivery,
catalog loading, hybrid recommendations, real row IDs, completion exclusions,
two-course inspection, and unsupported cohort gating. Browser host access failed;
rendering, responsive behavior, and localStorage still need a human browser check.

A separate jsdom client-flow test passed profile selection, shortlist save/remove,
saved-state restoration, comparison, evaluation table display and lexical-only
controls. It used mocked HTTP responses from the separately verified server
fixtures. `data/evaluation/client_smoke.json` records its scope. It is not a visual
test, real-browser localStorage test, or independent user study.

## Failure visualization for the technical demo

![Per-query nDCG@5 for six held-out goals](assets/failure-analysis.png)

This figure is generated directly from the existing saved title-on test outputs
by `python -m src.plot_failures` (optional `requirements-dev.txt`). It does not
add experiments or change metrics. Corresponding values and named returned
records are saved in `data/evaluation/failure_plot_data.json`. The ambiguous
query has zero lexical/hybrid nDCG under the incomplete labels, while semantic
is about .55. Every method returns unsupported content for the guarantee case;
zero there is the predefined empty-label convention. See the concrete failure
discussion above for causes and caveats.
