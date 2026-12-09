# Goal-first Course Compass: local operation

Run commands from the project root. The legacy edition and the rebuild are
separate. No command below uploads, publishes or submits the project.

## Start the prepared app

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-v2.txt
.venv/bin/python -m src.setup_model
.venv/bin/python -m src.compass_v2.server --port 8502
```

Open <http://127.0.0.1:8502>. The pinned encoder setup needs internet once;
normal recommendation requests run locally. The prepared index is included.
If the encoder or index is unavailable, the app explicitly uses the lexical
baseline. `--lexical-only` starts that mode deliberately. On this laptop the
environment, encoder and index are already prepared: only the last command is
needed after stopping an existing instance on that port.

To regenerate source/index artifacts from the registered catalog and academic
snapshots, use these commands in order. Existing packet corpus identity is
protected; changed sources require a new version, not overwriting reviewed data.

```sh
.venv/bin/python -m src.compass_v2.ingestion
.venv/bin/python -m src.compass_v2.rules
.venv/bin/python -m src.compass_v2.retrieval
```

Academic PDF copies are under `data/v3/sources`; the registry falls back to these
when the original Downloads paths do not exist. Development handouts and rubric
PDFs are not academic index inputs. JSON is the current runtime course/page
source; `catalog.sqlite3` is the corresponding ingestion snapshot. Feedback is
stored separately in `data/v3/runtime.sqlite3` and never automatically trains a
model. Saved profiles and course notes stay in browser local storage.

## Preserve and migrate the old profile

The old app still starts with `.venv/bin/python -m src.server`. For an explicit
export bridge, stop any existing server on 8501 and instead run:

```sh
.venv/bin/python -m src.compass_v2.migration --port 8501
```

Open `/profile-export` on the exact hostname used for the old app (for example
`http://localhost:8501/profile-export` versus `http://127.0.0.1:8501/profile-export`).
Browser storage differs by hostname and port. Download the original profile,
then use **Import profile** in the new app. It validates and translates the old
JSON. The old storage key and source files remain unchanged. A profile saved on
8501 is not silently available on 8502.

## Arrange actual review

Send the locally prepared `output/compass-independent-review.zip` to the reviewer
yourself. After unzipping, they can open `relevance-test-review.html` and
`skills-test-review.html` without Python, an account or internet. They should
inspect `intent-family-index.json`, provide their actual name/role, judge the
catalog evidence, attest only to review they performed, and download the reviewed
JSON files. They should not inspect model output or use final scores to revise
labels. All fields begin unknown, not negative.

For your development labels, open <http://127.0.0.1:8502/review>, select relevance
or skills and train/validation, then load and annotate. The local interface also
supports test annotation for the independent reviewer. Import/export is explicit;
local draft edits do not change frozen packets. The review endpoints are disabled
when the server is launched on a non-loopback host.

```sh
.venv/bin/python -m src.compass_v2.portable_review
.venv/bin/python -m src.compass_v2.review import /absolute/path/to/review.json
.venv/bin/python -m src.compass_v2.review status
```

Import all six actual review sets: relevance and skills, each with train,
validation and test. Test imports require complete labels and independent review
attestation. Relevance family grouping must be reviewed before freezing. Unknown
development labels are masked; they are never silently converted to negatives.
Skill training also requires at least three reviewed positive and three negative
training examples per supported skill and usable validation support.

```sh
.venv/bin/python -m src.compass_v2.review freeze
```

Freeze refuses missing reviews. No new reviews are currently imported, no new
benchmark is frozen, and final-test labels have never been evaluated. Do not
regenerate benchmark packets to change pools after reviewing model results.

## Train, select, evaluate and promote later

Only after actual review and freeze, choose new empty versioned output folders.
These commands are prepared, **not executed training results**:

```sh
.venv/bin/python -m src.compass_v2.ml skills --out models/v3/skills-run-001
.venv/bin/python -m src.compass_v2.ml rankers --out models/v3/rank-run-001 --skill-dir models/v3/skills-run-001
.venv/bin/python -m src.compass_v2.evaluation seal --run-dir models/v3/rank-run-001
.venv/bin/python -m src.compass_v2.evaluation test --run-dir models/v3/rank-run-001
.venv/bin/python -m src.compass_v2.registry --run-dir models/v3/rank-run-001
```

Review development results before sealing. The final ranking test reserves one
global access before opening labels and cannot be rerun to tune choices. A failed
post-access run stays recorded; diagnose it without adapting to test labels.
Selection is based on validation, never final-test scores. Restart the app after
explicit promotion. Until a compatible promoted bundle exists, learned ranking
is disabled. The prepared final evaluator reports ranking, not a completed
held-out skill-classification or human end-to-end grouping study.

## Verify and package

```sh
.venv/bin/python -m unittest discover -s tests/v2 -v
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
.venv/bin/python -m pip check
.venv/bin/python -m src.package_submission --goal-first
```

The original 53-file manifest is `data/v3/manifests/frozen_legacy.json`.
`output/course-compass-original-submission.zip` preserves the full December 4
archive. The new ZIP is local only and omits downloaded encoder weights,
credentials, local feedback and QA temporary files. Review source redistribution
permissions before a public repository. No Docker build or clean Linux install
has been verified; `deploy/v2/Dockerfile` is preparation only.
