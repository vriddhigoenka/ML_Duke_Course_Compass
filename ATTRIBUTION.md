# Attribution

## My Work

I conceived Course Compass and defined its course-discovery problem, product direction and learning goals. I selected and supplied the Duke
course and academic sources, directed career exploration and interface revisions, and completed a 24-pair training/validation relevance-label audit.

I started the initial design and code for data preparation, TF-IDF retrieval, embeddings, neural-network training, evaluation and the interface before using Codex.

## AI assistance

I used **OpenAI Codex to accelerate and extend the project**, including implementation,
debugging, experiment tooling, tests, interface refinements and documentation.
It generated or substantially revised portions of the final implementation; the
initial work described above does not mean every submitted file was hand-written.

The file-level comments identify AI-generated or AI-assisted code. This includes
the current `src/compass_v2/` application, original retrieval/training/evaluation
scripts, frontend code and test fixtures. The review interface and supporting
documentation were also developed with assistance.

The original relevance labels and the new benchmark goal prompts/candidate pools
were AI-authored. I reviewed 24 original training/validation judgments and changed
three grades in the separate audit; those changes were not applied to the frozen
training labels, model or reported scores. The expanded benchmark's relevance and
skill labels remain unknown until actual human review. Test fixtures use synthetic
labels to check code behavior; they are not evidence of recommendation quality.

Examples of AI-assisted work that required checking and correction include the
catalog suffix filter, current-profile comparison checks, out-of-fold predictions
for duplicate course listings, and binding the training plan before final-test
access. The ML audit reproduced the original selected model's weights exactly
and recomputed its saved metrics from recorded rankings. These checks support
implementation consistency, not expert validation of the labels or student outcomes.

I am responsible for reviewing, understanding and explaining the code and claims
I submit. See [the ML audit](docs/ML_AUDIT.md) for the checks and remaining limits.

## Data, models and libraries

Duke supplied the underlying catalog and academic materials, provided to this project by the student. Source documents, versions and excerpts are registered in `config/v2/source_registry.json` and `data/v3/`. The Duke wordmark and colors identify the university context; this independent student prototype is not endorsed by Duke. No redistribution license was supplied for the source files.

Semantic retrieval uses the pretrained
[sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
model, pinned to revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`
(Apache-2.0). The encoder was not fine-tuned.

The project uses Python, NumPy, scikit-learn, PyTorch, sentence-transformers, Transformers, pypdf, FastAPI, Pydantic, Starlette, Uvicorn and HTTPX. Each retains
its upstream license. Plain HTML, CSS and JavaScript implement the interface. Matplotlib supports optional experiment figures. Temporary formatter and browser
QA tools are development aids, not application dependencies.

Historical metrics and review limitations are documented in
[training results](docs/training_results.md), [label audit](docs/label_audit.md)
and [rebuild status](docs/rebuild/implementation_status.md).
