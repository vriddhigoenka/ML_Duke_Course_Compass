# Model artifacts

`python -m src.setup_model` downloads `sentence-transformers/all-MiniLM-L6-v2`
to this directory, saves the model locally, and caches both title-on and title-off
course embeddings. Model and cache artifacts are ignored by Git. The model is
approximately 90 MB; the first setup requires network access. Inference uses CPU.
The model card declares Apache-2.0. See ATTRIBUTION.md.

No fine-tuning occurs. Cache keys hash exact encoded course texts and model ID.
If intentionally changing the weights under the same ID, delete embedding caches
before rerunning setup. Normal application startup never downloads weights.
