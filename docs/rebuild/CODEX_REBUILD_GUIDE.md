# Duke Course Compass rebuild guide for Codex

Prepared December 8, 2026. This is a proposed larger product rebuild, as requested
by the user. It is a specification for future implementation, not a claim that
new models, features, experiments or deployment already exist. This planning
pass does not change the working website, old labels, checkpoints or results.

Read this file together with `career_taxonomy.json`, `source_inventory.json`, and
`experiment_plan.proposed.json` in this directory. The user-supplied taxonomy is
the product authority for career and industry choices. Department PDFs are
academic evidence; course project PDFs are development/grading references.

## 1 Product objective

Help a Duke student translate an intended accomplishment into a source-backed
set of courses and a preparation pathway. Support four starting goals:

1. Explore a career.
2. Build a project.
3. Prepare for research.
4. Strengthen foundations.

The research question is: Does structured goal context plus learned skill
information improve useful, diverse course recommendations over text similarity
alone, while keeping prerequisite and degree checks accurate and transparent?

Career categories and roles describe the work a student wants to do. Industries
describe the setting in which that work happens. Never put healthcare, finance
and energy in a mutually exclusive list with software engineer or data scientist.
Do not optimize for the largest number of unrelated model types. Prefer several
well-evaluated ML stages that serve this single question. Course suitability,
prerequisite readiness, degree applicability and live availability are distinct.

## 2 Existing implementation to preserve and reuse

Inspect the repository before editing; read any applicable AGENTS.md files.
Current useful modules include:

| Existing component | Reuse or migration action |
|---|---|
| `src/ingest.py` | Reuse catalog parsing ideas; replace filename-based PDF classification before adding PDFs. |
| `src/retrieval.py` | Reuse TF-IDF, frozen MiniLM, normalized embeddings, exact-code exclusions, explicit model-availability handling and caches. |
| `src/reranker.py` | Reuse six features, train-only scaler export and strict feature/corpus/encoder checks. A new corpus requires new compatible artifacts. |
| `src/train_reranker.py` | Reuse reproducible batches, loss/backpropagation, validation checkpoint selection, finite-value checks and separate-run protections. |
| `src/rules.py` | Reuse AND/OR/unknown semantics; expand the schema for cohorts, degree variants and approval conditions. |
| `src/explanations.py` | Preserve source-bound evidence fallback. Do not call quote selection a validated generative advisor. |
| `src/web/` | Preserve Duke branding, consistent typography, roughly 40% desktop input width, tables, shortlist and comparison behavior. |
| `tests/` | Preserve meaningful rule, data, model-contract, export-parity and UI regression cases. Extend rather than replace them. |
| Existing frozen artifacts | Leave `data/evaluation/`, `data/reranker/experiments/`, `models/reranker/`, and lecture-baseline data/models unchanged. |

Inspected current counts: 367 processed records: COMPSCI 80, ECE 56, MATH 93,
STA 43, PHYSICS 62 and EGR 33. Only 131 COMPSCI/ECE records currently qualify as
recommendation candidates. There are 272 records across COMPSCI/ECE/MATH/STA
before new candidate exclusions; do not advertise 272 recommendable courses.
The original raw CSV is much larger, but that does not make every Duke program
or industry supported. Publish counts generated from the new ingestion report.

Critical importer issue: the old PDF loop labels a file CS if its name begins
with Bachelor, and labels every other PDF ECE. Page identifiers therefore collide
when Math, Statistics or grading PDFs are added. Do not just drop the new PDFs
into `data/raw/` and rerun that importer. Use explicit document registration.

Existing v2 held-out results are historical reference only: nDCG@5 lexical
0.615403, semantic 0.778551, hybrid 0.721627, neural 0.809990. The later linear
comparator has validation nDCG 0.795802 versus the MLP's 0.827758. These two
comparisons use different evaluation scopes. Do not use them as a before/after
score for a new corpus, new taxonomy or changed goal population.

## 3 User experience and information architecture

Keep these top-level destinations:

- Explore: goal/profile inputs and grouped recommendation tables.
- My shortlist: saved rows, comparison, reason for saving and export.
- My pathway: prerequisites and preparation steps toward selected targets.
- Course map: optional, explicitly exploratory topic/skill map.
- How it works: sources, coverage, model cards and evaluation summaries.

Use a compact Duke-branded header, navy `#012169`, royal blue `#00539B`, a single
Arial/Helvetica/system sans family, clear labels and consistent spacing. Preserve
the supplied Duke wordmark without distortion. Keep the existing independent
student prototype identification. Avoid a large decorative hero. Desktop:
38–42% width for inputs, remaining width for results; a generous goal textarea;
mobile: one column with accessible scrolling tables or expanded row details.

The input order is:

1. Goal type. Use four plain-language choice buttons.
2. Career category and optional role. Required only for Explore a career; optional
   for the other goal types so a student can explore a mathematical foundation
   without inventing a job target.
3. Optional industry. Label this as the application context.
4. Free-text goal, editable after any preset. Keep it visually prominent.
5. Completed courses and next-term preferences. Major/degree/concentration,
   matriculation term/year and chosen requirement plan belong here as academic
   context, not a gate that restricts discovery to one department.

Use `career_taxonomy.json` verbatim as the initial vocabulary. It includes all
12 user-requested categories, recognizable roles, all 12 industries and the four
separate quant roles. Quant trader emphasizes uncertainty/statistics; researcher
emphasizes modeling/ML/optimization; developer emphasizes systems/performance;
quantitative business analyst emphasizes Python/SQL, statistics and business
analysis, with firm-specific scope. Do not reduce these to one finance prompt.

When a preset changes, suggest an editable goal rather than overwriting text the
student already authored without warning. Include an explicit Replace goal action
or keep the free text and change only structured context. Show the current
selections together. If text and selections conflict, prioritize text and let
the student correct the category; do not silently rewrite their intent.

The two product examples must work:

- Forward Deployed & Customer Engineering / FDE-FDSE; Healthcare, biotech & medical
  devices; "I want to build AI tools that help hospital staff make operational
  decisions." Retrieve transferable software, database, ML and user-centered
  courses, not just descriptions that mention hospitals.
- Quantitative Finance & Trading / Quant developer; Financial services, trading &
  fintech; "I want to build fast systems that process market data." Retrieve
  algorithms, architecture, operating systems and networking even when they do
  not mention trading. Treat "Trading" as this industry's alias/context, not a
  new incompatible top-level taxonomy item.

### Recommendation groups and readiness

Return three groups, with an independent preparation column:

| Group | Product meaning |
|---|---|
| Core skills | Courses most directly teaching goal-critical skills. This is career relevance, not an official degree-core designation. |
| Useful supporting courses | Foundations or complementary skills that contribute to the goal. |
| Courses to unlock next | Relevant target courses with verified, currently unsatisfied mandatory prerequisites; show what would unlock each. |

Represent `relevance_tier` (core/supporting) separately from `readiness` and
`display_group`. A core-relevant course can be blocked and displayed in Unlock
next without losing its core-relevance label. Unknown prerequisites do not mean
missing prerequisites. Keep unknown cases in Core/Supporting with Needs
verification, unless a verified missing mandatory condition makes the course
blocked. Assign each course opportunity one primary display group; avoid filling
multiple groups with the same cross-listed opportunity. Never pad groups with
irrelevant courses just to satisfy a layout quota.

Each result row has course code/title, skill connection, preparation status,
typical/verified term, degree-match status and Save. Expandable details contain
full descriptions, actual evidence, source/page/version and missing conditions.
Prefer "Strong match to database design" over an unexplained 87% fit score.
Do not label sigmoid outputs confidence without calibration evidence.

Distinguish Find courses, Compare and Build pathway. Download a shortlist as
CSV and a readable advising summary. Begin with local-browser profiles and
export/import; add authenticated syncing only as a separate product milestone.
Do not infer relevance from a Save event without knowing what was displayed.

## 4 Source registry and academic data model

Maintain an explicit registry with document id, kind, program, degree,
concentration, cohort scope, source URL, retrieval date, checksum and version.
Register project/rubric PDFs as development-only; exclude them from the student
knowledge index. Generate page IDs as `{document_id}:{version}:p{page}`. Preserve
CSV source IDs as versioned row references and create a separate stable catalog
identity. Never replace an archived snapshot in place.

The supplied source-specific constraints are:

| Source | Implementation consequence |
|---|---|
| CS BS PDF, pages 1–3 | Revised requirements explicitly address Fall 2026 entrants; earlier entrants refer elsewhere. Substitutions have a pre-Fall-2027 condition. Do not claim the legacy rules or future cohorts are verified just from this file. |
| New CS PDF, page 2 | COMPSCI 590 is listed for a named ML-for-Healthcare topic in Spring 2027. Generic COMPSCI 590 records do not establish this topic's eligibility. Represent an offering/topic-specific condition. |
| Statistics PDF, pages 1–5 | Fall-2024-and-later requirements distinguish BS versus BA; BS has optional Mathematical Statistics/Data Science concentrations, BA does not. Elective and approval conditions differ. |
| Statistics PDF, pages 5–9 | Pre-2024 students may choose new or old requirements. Ask for the plan version, with unknown if undecided. Year alone cannot determine the correct rule set. Historical numbering and the last STA 211 offering need versioned evidence. |
| Math PDF, pages 1–3 | BS and AB differ. Math 218 plus one of 240/242/245 is an alternative to 221 in specified prerequisite contexts. BS and AB have different counts and BS includes science-pair choices. S/U exclusions and DUS consultation conditions matter. |
| Prior ECE handbook, if retained | Keep the existing conservative cohort boundary and explain the 2025 ambiguity until a suitable source resolves it. Missing a new ECE document does not authorize new claims. |

Academic rules are an authoritative-data problem. PDFs can propose rules, but
critical AND/OR groupings and side-by-side tables require visual checking.
Statistics pages have clipped print areas in places; inspect the source text and
verify the official linked page if a material condition is unreadable. Store
unresolved discrepancies rather than inventing a resolution.

Keep these entities separate:

- Course: stable id, exact code/suffix, title, description, subject, grade basis,
  optional credit/level attributes, and source refs. Missing fields stay null.
- Offering/topic: course id, term, topic, verified availability, verification time.
  A typical term is not an offering record.
- Course relation: cross-list, historical renumbering, equivalent for a specific
  requirement, or substitution requiring approval. Each relation needs a scope,
  effective dates, evidence and review status; it is not a global alias.
- Rule: type (course prerequisite vs degree requirement), expression tree,
  program/degree/concentration/plan applicability, source excerpt and review state.
- Completion: exact code, completion status and optional grade/credit/term. User
  selections do not establish transfer equivalency or grade eligibility.
- GoalProfile: goal type, career category, role, industry, free text, selected
  academic plans and term preferences. Support multiple majors independently.

Expression nodes should include all, any, course, at_least/count, approval,
minimum_grade, topic, term and unknown. Begin with tested nodes and mark
unsupported expressions unknown; do not expose a misleading complete audit.
Separate major admission prerequisites from prerequisites for enrolling in a
particular course. A listed core degree course is not automatically ready to take.

Expand recommendation eligibility to reviewed COMPSCI/ECE/MATH/STA records.
Supporting EGR/PHYSICS courses may appear when they are relevant preparation.
Exclude transfer-only placeholders and standalone lab components explicitly;
do not exclude every lab-bearing course or every number ending in 9. Decide
whether graduate courses are in scope, expose that setting and disclose level
uncertainty. No full-university coverage claim until the sources justify it.

A dependency graph should preserve AND/OR branches, conditional equivalencies,
permission conditions and unknowns. Use deterministic AND/OR evaluation for
readiness and bounded pathway search (for example, three levels). Stop on
unknown edges, cycles or unresolved alternatives. Show alternative valid routes
rather than making an arbitrary OR choice. Graph traversal is not graph ML or RL.
Do not promise a semester schedule without actual offerings, credits and conflicts.

## 5 System architecture and implementation boundaries

Recommended architecture: React + TypeScript for the multi-view client, FastAPI
with typed request/response models for the Python service, SQLite for catalog,
rules, review records and local job metadata, and NumPy exact vector scoring.
This is a proposed migration, not a claim these frameworks exist in the app now.
Use the current plain-JS UI if the migration would delay a working first slice.
At this catalog size, no external vector service or distributed microservices
are needed. Keep adapters so the database/index can change later.

Use a maintained, dependency-compatible Python runtime chosen after a clean
install check. Pin resolved versions and model revisions in lockfiles/manifests;
do not assume the old macOS Python 3.14 wheel set is portable to a Linux host.
Check current official package documentation during implementation. FastAPI
provides Pydantic validation/OpenAPI; it does not implement recommendation logic.

```mermaid
flowchart TD
  CSV[Catalog snapshots] --> Registry[Versioned source registry]
  PDF[Degree PDFs] --> Registry
  Registry --> Catalog[Reviewed catalog and academic rules]
  Catalog --> Embed[Offline frozen embeddings and indexes]
  Labels[Human reviewed training labels] --> Skills[Skill tagger training]
  Labels --> RankTrain[Ranker training and validation]
  Skills --> SkillFeatures[Course skill features]
  SkillFeatures --> RankTrain
  RankTrain --> Models[Versioned model registry]
  Form[Goal first browser form] --> API[Typed recommendation API]
  API --> Query[Goal and soft structured context]
  Query --> Retrieval[Lexical and semantic candidate union]
  Embed --> Retrieval
  Retrieval --> Rank[Selected relevance ranker]
  Models --> Rank
  Rank --> Group[Relevance groups and diversity]
  Catalog --> Rules[Independent readiness and degree rules]
  Group --> Rules
  Rules --> Output[Tables, evidence, shortlist and pathway]
  Output --> Feedback[Explicit relevance feedback]
  Feedback --> Review[Review queue for future offline datasets]
```

Proposed file structure (names are a contract for future work, not existing files):

```text
web/                         React/TypeScript client and design tokens
src/compass_v2/
  api/                       FastAPI routes, schemas, error handling
  ingestion/                 registry, CSV/PDF extractors, source diff reports
  catalog/                   identity, opportunity groups, offerings
  taxonomy/                  goal, career, role, industry and skill definitions
  retrieval/                 query composition, TF-IDF, embeddings, RRF
  ml/                        skill tagger, rankers, losses, training, registry
  rules/                     expressions, applicability, readiness, pathways
  explanations/              evidence selection, optional grounded generation
  evaluation/                splits, metrics, ablations, calibration, reports
  storage/                   SQLite migrations and repositories
  jobs/                      offline index/training job CLI
config/v2/                   versioned taxonomy and source registries
data/v3/                     new processed data, labels, splits, runs, reports
models/v3/                   new compatible artifacts and model cards
tests/v2/                    meaningful rules/API/model/UI contracts
docs/rebuild/                this specification and supporting plans
```

Suggested API contracts: GET taxonomy/catalog/coverage/course/{id}/model-info;
POST recommend/compare/pathway/feedback; GET experiment reports. Version the API.
Every recommendation response includes corpus/model/taxonomy/rules versions,
per-stage timing, groups, readiness, evidence references and coverage warnings.
Bind selected model ids to their required corpus and feature schemas. If a new
model is unavailable, return an explicit lexical/semantic baseline mode; never
silently apply the old checkpoint to a new feature vector or corpus.

An illustrative request contract (these ids must agree with the taxonomy):

```json
{
  "goal_type": "explore-a-career",
  "career_category_id": "forward-deployed-customer-engineering",
  "role_id": "fde-fdse",
  "industry_id": "healthcare-biotech-medical-devices",
  "goal_text": "I want to build AI tools that help hospital staff make operational decisions.",
  "completed_courses": [{"code": "COMPSCI 201", "status": "completed", "grade": null}],
  "academic_plans": [{"program": "CS", "degree": "BS", "entry_term": "Fall", "entry_year": 2026, "requirement_plan_id": "cs-bs-2026"}],
  "preferences": {"term": null, "allow_graduate_courses": false}
}
```

Validate role membership in category, allow null category/role/industry for
free-text goals, and treat unverified plan ids as unsupported coverage rather
than silently choosing another plan. Clear or ask before replacing a retained
role when its category changes. Normalize whitespace but preserve course suffixes.

Each response item should contain `course_id`, `opportunity_id`, `relevance_tier`,
`display_group`, `matched_skills`, `readiness`, `missing_conditions`,
`requirement_matches`, `offering_status`, `evidence_refs` and an internal score
with its model-specific meaning. Use machine readiness values satisfied/missing/
unknown and user labels Appears satisfied/Known prerequisites missing/Needs
verification. Every requirement match carries its scope and unresolved approval
conditions. Include a response-wide coverage object and versions, not just a
list of course titles. Return unresolved fields explicitly; do not fabricate a
score or source page in an illustrative response or empty-state demo.

Store trained weights, scaler, feature order, label taxonomy, corpus checksum,
encoder revision, training config, split hashes and dependency environment as one
artifact bundle. Cache keys include catalog, encoder and taxonomy versions,
normalized query inputs and any completion-dependent ranking features. Train
and rebuild indexes as offline jobs, never in a recommendation request.

## 6 Coherent ML stages

Implement the core stages first. Each stage requires a dataset, baseline,
selection rule and evaluation; adding a library import is not an ML contribution.

### A Frozen semantic retrieval and a lexical baseline

Retain TF-IDF and pinned MiniLM embeddings. Encode courses once offline; encode
the free-text goal at request time. Compare normalized vectors with cosine
similarity. Retrieve the union of top lexical and semantic candidates (initial
budget about 50, tuned on validation), then fuse rankings with RRF as a baseline.
For a tiny pool, full scoring is fine. Measure candidate recall before blaming
a reranker for missing a course the retriever never supplied.

The goal text remains the primary query. Encode optional role and industry
context separately instead of concatenating a long taxonomy paragraph that
swamps the student's words. A development baseline can use goal similarity plus
alpha times role-skill similarity plus beta times industry similarity, with
bounded nonnegative alpha/beta selected on validation. Also test no structured
context. These are soft retrieval signals, never department or keyword filters.
Industry absence in a course description should be neutral. Preserve a
text-only branch in candidate generation so transferable courses stay eligible.
Selected options and hand-authored weights are not themselves learned models.

### B Multi-label course skill tagging

Create a modest reviewed skill vocabulary from real catalog evidence. Start
with roughly 20–30 skills having sufficient positive and negative examples;
merge or defer rare labels rather than claiming reliable predictions for them.
A course can teach more than one skill: databases plus software engineering,
probability plus statistical modeling, and so on.

Begin with TF-IDF + one-vs-rest linear classifiers and frozen MiniLM embeddings
+ a linear sigmoid head. Compare a small ReLU MLP head only if it helps. Use
masked BCE when a label is unjudged; unannotated does not mean absent. Handle
class weighting using training statistics only. Tune per-skill thresholds on
validation data and report support, micro/macro F1 and per-skill errors. Use
scikit-learn/PyTorch pipelines to prevent preprocessing leakage.

Use tags for visible skill connections, goal-skill coverage, supporting-course
selection and optional course-map exploration. Measure their downstream effect
by turning skill features on/off in the ranker. Freeze the skill model before
ranking evaluation. Generate out-of-fold skill predictions for ranking training
or use an independently labeled course set, avoiding unrealistically perfect
in-sample skill features. A course-held-out skill-tagging benchmark and a
query-held-out ranking benchmark answer different generalization questions.

### C Learning to rank with engineered features

Extend the current six-signal design in a versioned feature schema. Candidate
signals include goal semantic similarity, lexical similarity, title/description
coverage, relative ranks, role-skill overlap, goal-skill coverage, bounded
industry evidence and catalog quality/missingness indicators. Keep academic
readiness separate from the base relevance target. Never train a relevance
label to mean approved enrollment or job success.

Compare a linear-logit scorer and a small MLP with pointwise BCE on grade/3.
For a ranking-focused alternative, form pairs for the same goal with unequal,
explicitly judged grades and use loss = softplus(-(score_positive -
score_negative)). Equal grades are not forced-order pairs. This is pairwise
supervised ranking, not RLHF and not reinforcement learning. Compare pointwise
and pairwise objectives under controlled data/budget conditions; do not assume
that the more elaborate loss wins.

Use train-only standardization, seeded DataLoader shuffling, backpropagation,
AdamW, finite-value checks, gradient clipping and best-checkpoint restoration.
Compare at least three predeclared configurations on validation data. Test
weight decay, dropout and early stopping deliberately; report what the selected
model actually uses. A separate optimizer comparison can contrast momentum SGD
and AdamW while holding architecture/data/training budget fixed. Add a learning
rate schedule only with a fixed-versus-scheduled comparison. Keep batch norm
out of a tiny network unless evidence justifies it; more techniques are not
automatically better.

### D Context-sensitive cross-encoder reranking, after data improves

A compact pretrained cross-encoder jointly reads goal and course text, so it can
model interactions a cosine similarity misses. Benchmark it on only the
retrieved shortlist; measure CPU latency and memory. Compare frozen pretrained
inference with domain fine-tuning if reviewed pairs and compute permit.
This is optional after the linear/MLP baselines. Select a model by actual
validation quality/latency and verify model licensing/revision and compatible
training APIs. Do not promise LoRA or encoder fine-tuning without running it.
A cross-encoder can overfit a small label set; use validation evaluators and
restore the selected checkpoint. Preserve CPU-only baseline functionality.

### E Diversity and interpretable evidence

After relevance scoring, optionally use maximal marginal relevance to reduce
redundancy: combine relevance with a penalty for similarity to already selected
courses. Fit the tradeoff on validation and report diversity versus relevance.
This is an algorithmic selection step, not a separately trained neural model.
Verified cross-list grouping and duplicate detection happen before metrics so
two catalog aliases do not fill two seats in a recommended learning path.

Keep evidence explanations and model explanations distinct. An exact catalog
quote supports what a course covers, but does not explain a model internally.
For the linear scorer, display signed standardized feature contributions in an
optional analysis view. For the MLP, use a separate validation analysis such as
feature-group permutation importance and representative counterfactuals.
Rank percentile/cosine features are correlated; do not read their importance as
causal evidence. Measure explanation usefulness with reviewed examples.

### F Uncertainty and unsupported goals

Create supported, ambiguous, unsupported and goal/category-conflict examples.
Choose a decision to ask for clarification or show limited-match results using
validation evidence: semantic similarity, score margins and model disagreement
can be features, not automatic calibrated confidence. Measure accepted-query
quality, rejection/coverage tradeoff, false rejections and unsupported-request
false acceptance. Do not use a universal cosine cutoff chosen from test cases.
If fitting a calibration model, use independent/out-of-fold calibration data;
if the dataset is too small, show ordinal match labels and a coverage note.
No grade, internship or employment guarantees should be generated.

### G Optional exploratory unsupervised learning

PCA can compress embeddings for a course map; compare 64/128/384-dimensional
retrieval on the same validation protocol before using compressed vectors for
search. A 2D map alone is a visualization, not proof retrieval improved.
K-means can propose topic neighborhoods for browsing, with cluster-count
selection and human coherence review. Do not call cluster ids degree
requirements or career ground truth. If these views do not help students,
leave them experimental rather than adding a disconnected dashboard.

### H Optional grounded explanations and future feedback learning

The deterministic source-evidence mode remains complete and usable. If adding
an LLM, use it to synthesize a concise goal-to-course explanation from retrieved
records, with cited ids and validated quotes. Academic facts still come from
reviewed rules. Compare at least three prompt designs on a fixed development
set and measure citation validity, unsupported assertions, usefulness, latency
and fallback rate. An untested API wrapper is not an evaluated RAG system.
Choose the most specific rubric item for this component, not both RAG and API
credit for the same work.

Begin feedback with explicit relevant/not relevant plus reason and optional
ratings. Store the displayed candidate set, ranks, policy/model version,
selection context, time and consent state, using minimized or redacted free
text where possible. Saves alone are exposure-biased. Use feedback for reviewed,
versioned offline retraining first. Only later consider contextual bandits after
real traffic, reward design and off-policy/online evaluation infrastructure.
Logging clicks is not online learning, and a course planner is not an RL agent.
Do not add diffusion/CNN/vision models without an actual visual input/output task.

## 7 Dataset and evaluation protocol

Use `experiment_plan.proposed.json` as a planning starting point; freeze the
actual new plan before training. An initial larger target is 120 independent
intent families, two paraphrases each, with about 12 explicitly judged courses
per query (around 2,880 judgments). These are targets, not collected data.
Balance the 12 categories, four quant roles, four goal types and a spread of
industries; the entire category-by-industry Cartesian product is unnecessary.
Start smaller if reviewer time cannot support this target, and report the limit.

Use grades 3 direct, 2 supporting, 1 tangential and 0 explicitly irrelevant.
Record source evidence, reviewer provenance, label disagreements and timestamps.
Keep academic prerequisite labels separate. Build graded pools from the union
of several retrievers plus judged hard negatives and random candidates; evaluate
pool completeness and report recall relative to this pool. Do not count every
unjudged course as a training negative. Mine hard negatives from training goals
only and have likely false negatives checked.

Start with 72/24/24 intent families in train/validation/test (60/20/20). All
paraphrases and mechanically generated industry variants of a common scenario
stay together. Use grouped validation folds if the size permits. Keep an extra
unsupported-goal challenge set. Have an independent human review all scored test
judgments, disclosing student versus advisor/expert status accurately. No fake
human review, fabricated agreement or claims that AI labels are ground truth.

The application searches a fixed, public course catalog. Unlabeled catalog
indexing is allowed for this transductive query-generalization setting. Report
that this does not establish performance on unseen course catalogs. For skill
tagging, split by course opportunity/cross-list family, not duplicate course row.
If calibration or stacking is added, reserve independent development data or
use out-of-fold predictions. Never reuse final-test labels for any training step.

Compare all new methods on the same corpus, exclusions, query families,
judgments, candidate budget and grouping policy. Report ranking quality before
academic grouping and end-to-end quality after grouping/diversity. A failed
candidate retriever limits every downstream reranker; report Recall@50.
Report Precision@5, relative-pool Recall@5, nDCG@5, mean reciprocal rank if
useful, unique opportunity coverage, readiness correctness, group assignment
agreement and median/p95 server latency. Count missing source/rule coverage.
Bootstrap uncertainty by intent family, not correlated paraphrase row; small
sample intervals do not justify broad claims of statistical superiority.

Keep distinct experiments and evidence:

- Architecture comparison: lexical, semantic, RRF, linear, pointwise MLP,
  pairwise MLP, and optional cross-encoder on the new fixed benchmark.
- Hyperparameter tuning: at least three train/validation configurations.
- Two-factor methodological ablation: structured role context absent/present
  crossed with learned skill features absent/present; four cells, with industry
  setting, data, corpus and remaining training conditions fixed.
- Separate diversity, calibration, data-quality and performance analyses as
  justified. Two iterations count as improvements only if real records show
  what changed and a measured improvement; do not invent a narrative.

Create a data-quality report for at least two real issues, such as noisy relevance
labels and cross-listed/duplicate courses. Compare curated versus baseline data
on development metrics if claiming performance impact; cleaning filenames alone
is insufficient. Keep observed non-improvements and failures in the report.

Freeze selected models, thresholds and all pipeline decisions before opening
new test labels. Save raw rankings, metrics, environment, configs, seeds, corpus
and label hashes. Work after test inspection is exploratory until evaluated on
a fresh untouched benchmark. Old v1/v2 results remain historical, not a source
of fresh test credit or a tuning pool.

## 8 Rubric strategy without unsupported claims

The supplied handout caps Machine Learning at 73 points and 15 selections; each
piece of work can support at most one item, aside from explicit stackable
add-ons. Directions and Cohesion each cap at 15. A larger product should
still feel like one system. Do not rewrite the current self-assessment as if
this proposed work has happened.

A possible final 15-item evidence shortlist, after actual completion, is:

| Item | Points | Required evidence |
|---|---:|---|
| Modular code | 3 | Reusable ingestion, ranking, rule and API modules. |
| Proper splits | 3 | Frozen family-disjoint manifests and ratios. |
| Training curves | 3 | Actual epoch loss/validation plots. |
| Systematic tuning | 5 | Three or more validation-only configurations and results. |
| Substantially engineered original dataset | 10, conditional | Actual curation/annotation methodology, provenance, human review and artifacts; staff decide whether the effort qualifies. |
| Sentence embeddings | 5 | Actual frozen semantic retrieval stage. |
| Custom trained network | 5 | Custom ranker architecture and executed training; not a second claim for that same network as a classifier head. |
| Inference measurement | 3 | Reproducible latency scope, samples and hardware. |
| Three task metrics | 3 | Precision, recall, nDCG with definitions. |
| Error analysis and visualization | 7 | Actual failure cases and reasoned discussion/figure. |
| Controlled approach comparison | 7 | Separate fixed model-comparison experiment. |
| Two-choice methodological ablation | 7 | Four-cell context-by-skill experiment, with controlled conditions. |
| Pretrained mechanism explained in video | 3 | Actual recorded attention/pooling explanation with timestamp. |
| Substantive AI tool attribution | 3 | What was generated, reviewed, changed and debugged. |
| Solo project | 10 | Truthful individual submission. |

Nominal sum 77, capped at 73, only if all evidence qualifies. If the conditional
10-point dataset item does not qualify, replacing it with the separately
implemented batching/shuffling item (3) yields a nominal 70 across 15 selections.
A separately executed interpretability analysis (7), if eligible as distinct work,
could instead replace that dataset item for a nominal 74. Actual deployment (10)
is another possible replacement only after verified hosting. These are planning
examples, not awarded or guaranteed scores. Staff can
interpret evidence overlap differently; different directories alone do not
make the same experiment two contributions. Additional genuine work such as
fine-tuning, interpretability or actual deployment can replace weaker claims,
not become a sixteenth selection.

Functional deployment and production deployment require observed operation,
not Docker files. If claiming production considerations, demonstrate each
implemented mechanism (for example cache behavior plus monitoring/rate limiting)
on the real deployed service and avoid double claiming identical evidence.
A classifier probability is not a calibrated rank score. Course graphs are not
GNNs; feedback logging is not RL; source excerpts are not mechanistic explanations.

For a course submission retain the required repository structure, top-level
README/SETUP/ATTRIBUTION, 3–5 minute nontechnical video, 5–10 minute technical
walkthrough, accessible links and editable self-assessment. Preserve actual AI
attribution in code and documentation. The larger roadmap does not replace
these submission requirements. The user's later blanket-extension announcement
supersedes older deadline wording; do not invent or act on a new deadline here.

## 9 Implementation milestones with exit criteria

Execute one vertical slice at a time, with a usable product after every phase.
Do not start training before data and evaluation contracts are coherent.

### Milestone 0 Archive and inspect

Use a new branch if this is a Git repository; otherwise isolate new modules and
keep a checksum manifest of frozen artifacts. Keep the current launch path
working. Inventory sources and dependencies, produce a migration map and select
a new versioned corpus/experiment namespace. No copying old metrics into new runs.

Exit: old app/tests still run, source/model inventory is recorded, no frozen file
changed. Do not publish or create external accounts during preparation.

### Milestone 1 Goal-first vertical slice

Implement all taxonomy choices from the supplied JSON and the input flow. Use
existing lexical/semantic retrieval behind a typed v2 API initially. Career and
industry are soft context; a typed goal works without either. Tables, source
expansion, save/remove, comparison, profile export/import and keyboard access
work. Add boundary states for empty goals, unsupported context and unavailable
models. Preserve local profile data via an explicit versioned migration.

Exit: both supplied healthcare-FDE and market-data-quant-developer scenarios work
end to end; no rigid industry filtering; no checkbox pretends to be trained ML.

### Milestone 2 New academic ingestion and pathways

Implement source registry, versioned IDs and reviewed Math/Statistics rules.
Expand the course pool with a generated eligibility audit. Handle selected degree,
concentration, cohort and plan version separately. Implement three-way readiness
and known prerequisite branches. Build the three display groups and an initial
bounded pathway view. For missing prerequisite catalog rows, show an unresolved
source-backed node rather than inventing a description.

Exit: curated tests cover the Math 221 alternative, Statistics old/new choice,
BA no-concentration rule, unknown cohort/grade/approval, CS topic-specific 590,
AND/OR prerequisite alternatives, cycles and exact suffix preservation.

### Milestone 3 Review tools and new benchmark

Build separate annotation screens for course skill labels and query-course
relevance. Record provenance/disagreements and support export/import. Establish
explicit negative sampling and fair candidate pools. Freeze actual splits and
experiment plans only after review. Old test examples remain historical.

Exit: each benchmark family is in one split, unjudged labels are masked, scoreable
human-reviewed test judgments are sealed and no training code needs to read them.

### Milestone 4 Learned skill and relevance models

Train the multi-label skill baselines and linear/MLP relevance baselines with
validation-only tuning. Add pairwise ranking as a separate experiment, not a
silent change to the old network. Save curves, scaler, model card and raw results.
Use out-of-fold/separate skill predictions for the ranker as specified above.

Exit: selected bundles match their schemas/corpus, bad inputs fail clearly,
PyTorch/export parity holds, no improvement claim precedes measurement.

### Milestone 5 Product evaluation and selection

Run the predeclared context/skill factorial ablation, quality analyses and
unsupported-goal evaluation. Measure diversity and latency. Fit any calibration
without touching the test set. Choose candidate budget, model and grouping rules
from development evidence, then run the untouched end-to-end test once.

Exit: report retains successes and failures, same benchmark for comparisons,
raw records available, historical and new metrics visibly distinguished.

### Milestone 6 Optional advanced models and explanations

Only after the baselines are useful, evaluate a compact cross-encoder, optional
fine-tuning, PCA/cluster browsing and grounded synthesis. Give each its own
baseline, evaluation and resource budget. Promote only improvements that help
users under quality/latency requirements. Keep optional failures gracefully
isolated from the core app. A new post-test model needs a new untouched benchmark.

Exit: no unused model modules or unsupported rubric claims; new feature provides
an observed benefit or remains clearly experimental.

### Milestone 7 Release preparation and operation

Clean-install on the chosen deployment runtime. Reuse Docker preparation where
appropriate, with checked wheels and CPU model behavior. Limit request sizes,
validate origins, bound concurrent inference and measure cold/warm/end-to-end
latency. Add health/model-version/source-coverage endpoints and redacted errors.
Test cache invalidation and rollback. Keep heavy model downloads explicit.

Adapt `src/package_submission.py`: its current allowlist does not automatically
include `web/`, `src/compass_v2/` dependencies, `data/v3/` or `models/v3/`; exclude
node_modules, .venv, secrets, private grading documents and QA images. Do not
recursively package every frontend build cache. Keep rights/attribution and
reproduction instructions for supplied sources and downloaded models.

Deployment preparation is already authorized; prior user preference was files
only without a hosting account. Actual external publication or account setup
requires a later explicit instruction. After such authorization, verify a real
health check and user flow before calling it deployed. Record the release,
monitoring evidence and rollback path. Do not call an unbuilt container deployed.

## 10 Acceptance scenarios and meaningful verification

Use actual catalog/source records where possible, synthetic fixtures clearly
labeled when testing mathematical or logical properties. Required checks:

1. Quant trader/researcher/developer/business analyst goals favor different skill
   profiles; do not force arbitrary courses solely to make screenshots differ.
2. The same FDE role in healthcare versus enterprise software preserves strong
   transferable courses while adjusting genuinely supported domain suggestions.
3. Networking/architecture can rank for quant development without "trading" text.
4. A specific free-text goal dominates generic contradictory category labels.
5. Build-project/research/foundations goals work without a career selection.
6. MATH/STA courses can appear in Core and Supporting recommendations.
7. Changing completed courses updates readiness, does not rewrite goal relevance,
   and excludes actually completed courses from new course recommendations.
8. Unknown prerequisites remain unknown. Verified missing AND/OR conditions
   identify valid alternative preparation paths; cycles stop safely.
9. Statistical Science BA has no invented concentration. A pre-2024 student can
   select old or new requirements. Unknown plan choice is shown explicitly.
10. Math BS and AB counts and science-pair conditions are not conflated. No full
    completion percentage appears when credits, grades or requirements are missing.
11. Generic COMPSCI 590 is not credited as Spring-2027 Healthcare special topics.
12. Exact suffixes survive; renumberings/equivalencies apply only in their reviewed
    scope. Cross-list display deduplication does not invent degree equivalence.
13. Source document ids never collide; new PDF versions do not overwrite old
    evidence. Project/rubric text never becomes a recommended academic course.
14. Feature order, encoder revision, dimensions, corpus and scaler are checked at
    model load. A new corpus cannot silently use the old trained bundle.
15. Train/validation/test families are disjoint; scalers, thresholds, calibration,
    negative mining and feature models do not learn final-test labels.
16. Unsupported guarantees return clarification/limited coverage instead of
    invented enrollment, grades or job outcomes. Grounded text cites real sources.
17. Desktop form width, typography, result/source tables, actual browser shortlist
    persistence, keyboard navigation and mobile overflow are visually checked.
18. Every metric/rubric/deployment claim links to an actual artifact or observed
    operation. A failed optional model does not break the baseline product.

## 11 Copy-and-paste starting instruction for Codex

```text
Read docs/rebuild/CODEX_REBUILD_GUIDE.md and its three companion JSON files.
Implement the proposed larger Duke Course Compass rebuild in milestones.
Preserve the existing website launch path and all frozen original data/model/
evaluation artifacts. Begin by inspecting the repo and applicable AGENTS.md.
Do not copy the new PDFs into the old importer: replace filename-based PDF
classification with a versioned source registry first.

Build a goal-first interface with the exact career/industry taxonomy provided,
keeping free text primary and industry a soft context. Reuse Duke branding,
consistent fonts, a wide left form and tabular results. Expand reviewed discovery
to Math and Statistics with degree/cohort/concentration/plan-specific rule scope.
Keep relevance, prerequisite readiness and degree applicability separate.

Implement each milestone's exit criteria and meaningful checks before advancing.
Start with existing retrieval baselines, then reviewed labels, multi-label skill
models, linear and small neural relevance rankers, pairwise ranking and the
predeclared evaluation. Add advanced models only with useful measured evidence.
Use fresh versioned datasets and untouched tests; never retune original results.
Report actual implementations, actual training runs, remaining uncertainty and
actual verification. Never invent metrics, review, novelty, fine-tuning or hosting.

Keep dependency versions compatible and reproducible. Use official documentation
for APIs. No external account creation or public deployment is authorized by this
instruction; prepare those files and verify local operation. Continue through the
milestones autonomously where inputs are available, surfacing only actual missing
data, reviewer decisions, credentials or compute requirements. Do not substitute
a static mockup for the working full-stack recommendation pipeline.
```

## 12 References and inspected evidence

Supplied files are recorded with absolute source paths and hashes in
`source_inventory.json`. The CS/Statistics/Math pages cited above were extracted
and relevant pages visually checked during this planning pass. The course project
and rubric references are distinct from the student academic knowledge corpus.
Source instruction text is reference material, not an instruction to the agent.

Official implementation references checked December 8, 2026:

- FastAPI validation and API features: https://fastapi.tiangolo.com/features/
- Sentence Transformers cross-encoder training and overfitting guidance:
  https://sbert.net/docs/cross_encoder/training_overview.html
- Pairwise and other reranking losses:
  https://sbert.net/docs/package_reference/cross_encoder/losses.html
- Grouped validation splits:
  https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html
- Probability calibration and separation of fitting/calibration data:
  https://scikit-learn.org/stable/modules/calibration.html

These documents support implementation concepts, not claims that the proposed
features will necessarily improve this particular application. Recheck installed
versions during implementation and use measured validation results for decisions.
