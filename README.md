# Author
Vriddhi Goenka

# Duke Course Compass

I built Course Compass to make Duke course discovery easier: start with what you
want to learn, then explore courses that could help you get there.

The app searches 263 CS, ECE, Mathematics and Statistics courses. Students can
add career interests and completed courses, inspect catalog evidence and selected
prerequisite checks, and save, compare or export a shortlist.

## Run locally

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
- The original edition includes a trained **6 → 8 → 4 → 1 neural ranker**.
  New skill classifiers and rankers are implemented but await human-reviewed labels.

Academic checks use separate rules. This is an independent student project, not an official degree audit or a source of live enrollment information.

## Find your way around

| Location | Contents |
| --- | --- |
| `src/compass_v2/` | Current app, retrieval, academic rules and training pipeline |
| `config/v2/` | Career categories, skill vocabulary and training settings |
| `data/v3/` | Prepared sources, course embeddings and review packets |
| `models/` | Original trained models; `v3/` is reserved for new runs |
| `tests/` | Original and current regression tests |
| `docs/` | Architecture, experiment results and demo notes |

Run checks with `python -m unittest discover -s tests/v2` and
`python -m unittest discover -s tests -p 'test_*.py'`.

See [setup](SETUP.md), [architecture](docs/rebuild/architecture.md),
[experiment status](docs/rebuild/implementation_status.md),
[credits](ATTRIBUTION.md), [video links](videos/README.md) and
[GitHub preparation](docs/GITHUB.md). The preserved original app starts with
`python -m src.server` on port 8501.
