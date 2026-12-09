# Setup

The current app is `src.compass_v2.server`; the original app remains available
as `src.server`. They use ports 8502 and 8501 respectively.

## Current app

```sh
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements-v2.txt
python -m src.setup_model
python -m src.compass_v2.server --port 8502
```

The prepared course data and embedding index are included. Model setup needs
internet once; normal inference runs locally. If the model cannot be downloaded,
use `python -m src.compass_v2.server --lexical-only --port 8502`.
On this laptop, the existing `.venv` and downloaded model can be reused.

## Check the code

```sh
python -m unittest discover -s tests/v2 -v
python -m unittest discover -s tests -p 'test_*.py' -v
python -m pip check
```

No API key or paid service is required for the current app. Ignore `.venv/`,
model downloads and local output when preparing GitHub.

For rebuilding the index, migrating a saved profile, reviewing labels or running
new experiments, use [the detailed runbook](docs/rebuild/RUNBOOK.md).
New supervised training requires actual reviewed labels; it is not a setup step.
Deployment files are prepared in `deploy/v2/` but have not been built or deployed.
