# Duke Course Compass

**Project by Vriddhi Goenka**

I built Course Compass to make Duke course discovery easier: start with what you want to learn, then explore courses that could help you get there. I developed the project idea and initial work across data preparation, retrieval, embeddings,
neural ranking, evaluation and the interface.

## What it Does

The app searches 263 CS, ECE, Mathematics and Statistics course listings. Students can
add career interests and completed courses, inspect catalog evidence and selected
prerequisite checks, and save, compare or export a shortlist.

## Quick Start

Tested with Python 3.14. On this laptop, the environment and model are already
prepared; run the last command to start the app.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements-v2.txt
python -m src.setup_model
python -m src.compass_v2.server --port 8502
```

Open **http://127.0.0.1:8502**. Model setup downloads the pretrained encoder once.
For offline keyword search, add `--lexical-only` to the server command.

## How ML is used

- **TF-IDF** matches informative words in the goal and catalog.
- **MiniLM embeddings** find courses with similar meaning; the encoder stays frozen.
- **Rank fusion** combines keyword and semantic rankings.
- The original 131-course experiment includes a trained **6 → 8 → 4 → 1 neural
  ranker** that combines retrieval features.

The 263-course website uses TF-IDF, frozen MiniLM and rank fusion. The original neural experiment is documented separately so each result has a clear scope. Academic checks use separate rules. This is an independent student project, not an official degree audit or a source of live enrollment information.

## Evaluation

The original 131-record catalog was evaluated on 10 held-out goals:

| Method | Precision@5 | Recall@5 | nDCG@5 |
| --- | ---: | ---: | ---: |
| TF-IDF | 0.500 | 0.545 | 0.615 |
| Semantic | 0.640 | 0.695 | 0.779 |
| Hybrid | 0.580 | 0.640 | 0.722 |
| Neural ranker | 0.640 | 0.695 | 0.810 |

## Find your way around

| Location | Contents |
| --- | --- |
| `src/compass_v2/` | Current app, retrieval, academic rules and training pipeline |
| `config/v2/` | Career categories, skill vocabulary and training settings |
| `data/v3/` | Prepared sources, course embeddings and review packets |
| `models/` | Original trained weights and versioned release structure |
| `data/v4/`, `config/v4/` | Relevance-review benchmark and fixed experiment plan |
| `tests/` | Original and current regression tests |
| `docs/` | Architecture, experiment results and demo notes |

Run checks with `python -m unittest discover -s tests/v2` and
`python -m unittest discover -s tests -p 'test_*.py'`.

See [setup](SETUP.md), [architecture](docs/rebuild/architecture.md),
[experiment status](docs/rebuild/implementation_status.md),
[credits](ATTRIBUTION.md), [video links](videos/README.md) and
[GitHub preparation](docs/GITHUB.md). The preserved original app starts with
`python -m src.server` on port 8501.
