# Attribution

## Vriddhi Goenka — project author

I conceived Duke Course Compass and defined its course-discovery problem, product direction and learning goals. I selected and supplied the Duke catalog and academic sources, shaped career exploration, and directed the interface and project revisions.

I started the initial design and code for data preparation, TF-IDF retrieval, embeddings, neural-network training, evaluation and the interface before using Codex. I also completed a 24-pair training/validation relevance audit, recording 21 agreements and three revised judgments separately from the frozen experiment.

## Development assistance

I used OpenAI Codex to accelerate and extend implementation, debugging, experiment tooling, tests, interface refinements and documentation. It revised portions of the final code, including the expanded application and its review, comparison, ablation and release tooling. File-level comments identify AI-generated or AI-assisted code.

AI authored the original relevance labels and the new benchmark goal prompts and candidate pools. My 24-pair audit did not alter the original frozen labels, weights or reported scores. Synthetic test labels check software behavior; they are separate from human relevance judgments. The [ML quality report](docs/ML_QUALITY.md) records the evidence and review status for each experiment.

I am responsible for understanding, checking and explaining the submitted code and results. The [ML audit](docs/ML_AUDIT.md) documents reproducibility checks.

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
