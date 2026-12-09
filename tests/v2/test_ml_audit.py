"""AI-generated regression tests for the ML consistency audit. See ATTRIBUTION.md.

All labels/models here are synthetic fixtures, not course relevance evidence.
"""

import copy
import json
from pathlib import Path
import re
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from src.compass_v2 import ROOT, CONFIG
from src.compass_v2.evaluation import validate_selection_plan
from src.compass_v2.ml import assign_oof_predictions, feature_rows, sha
from src.compass_v2.retrieval import MODEL_ID, MODEL_REVISION, SKILLS
from src.compass_v2.registry import ActiveModel, activate
from src.compass_v2.schemas import GoalProfile
from src.compass_v2.api import create_app
from fastapi.testclient import TestClient


class MLAuditTests(unittest.TestCase):
    def selection(self):
        best = dict(id="fixture-best", validation_ndcg=0.8, validation_bce=0.3)
        other = dict(id="fixture-other", validation_ndcg=0.6, validation_bce=0.2)
        return dict(
            plan_sha256=sha(CONFIG / "training_plan.json"),
            architecture_tuning=[best, other],
            selected=copy.deepcopy(best),
            development_hashes={
                "relevance-train.json": "synthetic",
                "relevance-validation.json": "synthetic",
            },
        )

    def test_oof_predictions_cover_every_alias_of_held_out_opportunity(self):
        pool = [
            dict(id="canonical", opportunity_id="same-text"),
            dict(id="alias", opportunity_id="same-text"),
            dict(id="different", opportunity_id="different-text"),
        ]
        predictions = np.full((3, 2), 0.99)
        available = np.ones((3, 2), dtype=bool)
        assign_oof_predictions(
            pool,
            ["canonical"],
            [[0.2, 0.3]],
            [True, False],
            predictions,
            available,
        )
        np.testing.assert_allclose(predictions[:2], [[0.2, 0.3], [0.2, 0.3]])
        np.testing.assert_array_equal(available[:2], [[True, False], [True, False]])
        np.testing.assert_allclose(predictions[2], [0.99, 0.99])

    def test_selection_seal_rejects_changed_plan_and_post_validation_choice(self):
        selection = self.selection()
        validate_selection_plan(selection)
        selection["plan_sha256"] = "different-plan"
        with self.assertRaisesRegex(ValueError, "Training plan changed"):
            validate_selection_plan(selection)
        selection = self.selection()
        selection["selected"] = selection["architecture_tuning"][1]
        with self.assertRaisesRegex(ValueError, "validation-only choice"):
            validate_selection_plan(selection)

    def test_skill_features_reject_reordered_vocabulary_and_changed_patterns(self):
        index = SimpleNamespace(
            report={"corpus_sha256": "synthetic"},
            pool=[],
            rank=lambda *args, **kwargs: ([], {}, "hybrid", None),
        )
        valid = dict(
            corpus_sha256="synthetic",
            encoder=MODEL_ID,
            encoder_revision=MODEL_REVISION,
            course_ids=[],
            skill_ids=[s["id"] for s in SKILLS["skills"]],
            skills_sha256=sha(CONFIG / "skills.json"),
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "selection.json"
            for change in [
                {"skill_ids": list(reversed(valid["skill_ids"]))},
                {"skills_sha256": "different-patterns"},
            ]:
                with self.subTest(change=change):
                    path.write_text(json.dumps({**valid, **change}))
                    with self.assertRaisesRegex(ValueError, "vocabulary"):
                        feature_rows(
                            GoalProfile(goal_text="Database systems"), index, folder
                        )

    def test_selection_requires_finite_metrics_and_both_development_hashes(self):
        selection = self.selection()
        selection["architecture_tuning"][0]["validation_ndcg"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite validation"):
            validate_selection_plan(selection)
        selection = self.selection()
        selection["development_hashes"] = {}
        with self.assertRaisesRegex(ValueError, "Both frozen"):
            validate_selection_plan(selection)

    def test_promotion_rejects_report_from_another_selection(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            folder = Path(folder)
            (folder / "selection.json").write_text(json.dumps(self.selection()))
            seal = dict(selection_sha256=sha(folder / "selection.json"))
            (folder / "final-selection.seal.json").write_text(json.dumps(seal))
            (folder / "final-test-results.json").write_text(
                json.dumps(
                    dict(
                        status="Actual one-time independent-reviewed test evaluation",
                        selection_seal={"selection_sha256": "a-different-run"},
                    )
                )
            )
            with self.assertRaisesRegex(ValueError, "Invalid or changed"):
                activate(folder)

    def test_learned_mode_handles_all_courses_excluded(self):
        model = object.__new__(ActiveModel)
        model.index = None
        model.skill_dir = None
        model.metadata = dict(role_context=True, skill_features=True)
        with patch("src.compass_v2.registry.feature_rows", return_value=[]):
            self.assertEqual(model.rank(GoalProfile(goal_text="Database systems")), [])

    def test_source_files_have_file_level_ai_attribution(self):
        missing = []
        marker = re.compile(r"AI[- ](?:generated|authored|curated)|OpenAI Codex", re.I)
        for folder in ["src", "tests"]:
            for path in (ROOT / folder).rglob("*"):
                if path.suffix in {".py", ".js", ".css", ".html", ".cjs"}:
                    if not marker.search(path.read_text()[:600]):
                        missing.append(str(path.relative_to(ROOT)))
        self.assertEqual(missing, [])

    def test_api_and_service_describe_a_fixture_learned_model_consistently(self):
        app = create_app(semantic=False)
        engine = app.state.engine
        profile = GoalProfile(goal_text="Database systems", method="lexical")
        rows, _, _, _ = engine.index.rank(profile)
        # A fake scorer exercises response contracts only; no model is trained.
        engine.active = SimpleNamespace(
            metadata={"id": "synthetic-fixture", "weights_sha256": "fixture"},
            rank=lambda profile: rows[:2],
        )
        with TestClient(app) as client:
            info = client.get("/api/v2/model-info").json()
            experiments = client.get("/api/v2/experiments").json()
            self.assertTrue(info["trained_ranker_available"])
            self.assertTrue(experiments["available_models"]["trained_ranker_available"])
            self.assertNotIn("Locked", experiments["new_final_test"])
            result = client.post(
                "/api/v2/recommend",
                json={"goal_text": "Database systems", "method": "learned"},
            ).json()
            self.assertEqual(result["method"], "learned")
            items = [item for group in result["groups"].values() for item in group]
            self.assertTrue(items)
            self.assertTrue(all("logit" in item["score_meaning"] for item in items))
