"""AI-generated protocol tests with isolated synthetic labels, never human evidence."""

import copy
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.compass_v2 import ROOT
from src.compass_v2 import quality as q
from src.compass_v2.schemas import GoalProfile
from src.compass_v2.api import create_app


class FakeIndex:
    def __init__(self):
        self.model = object()
        self.report = {"corpus_sha256": "SYNTHETIC-CORPUS"}
        self.pool = [
            dict(
                id="fixture:" + str(i),
                opportunity_id="fixture-op:" + str(i),
                code="FIX " + str(i),
                title="Synthetic fixture " + str(i),
                description="Synthetic test data",
                source={"id": "fixture"},
            )
            for i in range(8)
        ]
        self.byid = {c["id"]: c for c in self.pool}

    def rank(self, profile, include_unmatched=False):
        rows = [
            dict(
                course=c,
                score=8 - i,
                features=[(8 - i) / 8, i / 8, 0.1, 0.2, (8 - i) / 8, i / 8],
                role_semantic=0.2,
                industry_semantic=0.1,
                topics=[],
            )
            for i, c in enumerate(self.pool)
        ]
        return rows, {}, profile.method, None


class QualityTests(unittest.TestCase):
    def test_real_packet_is_small_ungraded_and_family_disjoint(self):
        groups = []
        total = 0
        for split, count in [("train", 12), ("validation", 4), ("test", 4)]:
            packet = q.packet(split)
            self.assertEqual(len(packet["queries"]), count)
            groups.append({x["family_id"] for x in packet["queries"]})
            for x in packet["queries"]:
                self.assertEqual(len({j["opportunity_id"] for j in x["judgments"]}), 8)
                self.assertTrue(all(j["grade"] is None for j in x["judgments"]))
                total += len(x["judgments"])
        self.assertEqual(total, 160)
        self.assertFalse(
            groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2]
        )

    def test_no_training_or_final_test_without_reviews_and_seal(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(q, "DATA", Path(folder)),
        ):
            with self.assertRaisesRegex(ValueError, "reviewed benchmark"):
                q.train(Path(folder) / "model")
            self.assertFalse((Path(folder) / "model").exists())
            with self.assertRaisesRegex(ValueError, "Seal validation"):
                q.test(Path(folder) / "model")
        with self.assertRaises(ValueError):
            q.packet("../outside")

    def test_unknown_partial_review_stays_unknown(self):
        original = q.packet("train")
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.object(q, "DATA", Path(folder)),
        ):
            folder = Path(folder)
            q.dump(folder / "train.packet.json", original)
            q.dump(
                folder / "manifest.json",
                {
                    "packet_hashes": {
                        "train.packet.json": q.sha(folder / "train.packet.json")
                    }
                },
            )
            value = copy.deepcopy(original)
            value.update(
                packet_sha256=q.sha(folder / "train.packet.json"),
                reviewer="SYNTHETIC TEST FIXTURE",
                family_grouping_reviewed=False,
                family_answers={},
            )
            value["queries"][0]["judgments"][0]["grade"] = 3
            file = folder / "review.json"
            q.dump(file, value)
            result = q.import_review(file)
            self.assertEqual(result["reviewed"], 1)
            self.assertEqual(result["unknown"], 95)
            self.assertIsNone(
                q.reviewed("train")["queries"][0]["judgments"][1]["grade"]
            )
            value["queries"][0]["judgments"][0]["grade"] = True
            q.dump(file, value)
            with self.assertRaisesRegex(ValueError, "Grades"):
                q.import_review(file)

    def test_selected_baseline_is_not_reported_as_neural(self):
        app = create_app(False)
        engine = app.state.engine
        profile = GoalProfile(goal_text="Database systems", method="lexical")
        rows, _, _, _ = engine.index.rank(profile)
        engine.active = SimpleNamespace(
            metadata={"id": "fixture-baseline", "method": "lexical"},
            trained=False,
            version="fixture-version",
            rank=lambda profile: rows,
        )
        with TestClient(app) as client:
            info = client.get("/api/v2/model-info").json()
            self.assertFalse(info["trained_ranker_available"])
            self.assertTrue(info["reviewed_selection_available"])
            response = client.post(
                "/api/v2/recommend",
                json={"goal_text": "Database systems", "method": "selected"},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["method"], "lexical")
            self.assertEqual(response.json()["versions"]["ranker"], "fixture-version")
            self.assertEqual(
                client.post(
                    "/api/v2/recommend",
                    json={"goal_text": "Database systems", "method": "learned"},
                ).status_code,
                400,
            )

    def test_synthetic_full_workflow_freezes_trains_seals_once_and_promotes(self):
        # All fabricated labels live in a TemporaryDirectory and disappear.
        # They verify mechanics only and never enter data/v4 or real models.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            plan = copy.deepcopy(q.plan())
            plan.update(
                epochs=2,
                patience=1,
                rank_configs=[
                    dict(
                        id="fixture",
                        hidden=[4],
                        lr=0.003,
                        dropout=0.0,
                        weight_decay=0.01,
                    )
                ],
            )
            planfile = root / "plan.json"
            q.dump(planfile, plan)
            taxonomy = root / "config/v2/career_taxonomy.json"
            taxonomy.parent.mkdir(parents=True)
            taxonomy.write_bytes((ROOT / "config/v2/career_taxonomy.json").read_bytes())
            hashes = {}
            packets = {}
            index = FakeIndex()
            for split, count in [("train", 12), ("validation", 4), ("test", 4)]:
                queries = []
                for i in range(count):
                    queries.append(
                        dict(
                            id=split + str(i),
                            family_id=split + "family" + str(i),
                            split=split,
                            profile=GoalProfile(
                                goal_text="Synthetic fixture goal " + str(i)
                            ).model_dump(),
                            judgments=[
                                dict(
                                    course_id=c["id"],
                                    opportunity_id=c["opportunity_id"],
                                    grade=None,
                                )
                                for c in index.pool
                            ],
                        )
                    )
                packet = dict(
                    split=split,
                    queries=queries,
                    corpus_sha256="SYNTHETIC-CORPUS",
                    family_review={"cross_split_similarity_flags": []},
                )
                file = data / (split + ".packet.json")
                q.dump(file, packet)
                hashes[file.name] = q.sha(file)
                packets[split] = packet
            q.dump(
                data / "manifest.json",
                dict(
                    packet_hashes=hashes,
                    plan_sha256=q.sha(planfile),
                    corpus_sha256="SYNTHETIC-CORPUS",
                ),
            )
            with (
                patch.object(q, "ROOT", root),
                patch.object(q, "DATA", data),
                patch.object(q, "PLAN_FILE", planfile),
                patch.object(q, "ACTIVE", root / "models/v4/active.json"),
                patch.object(q, "Index", FakeIndex),
                patch.object(q, "encoder_checksum", return_value="SYNTHETIC-ENCODER"),
            ):

                def submit(split):
                    value = copy.deepcopy(packets[split])
                    value.update(
                        packet_sha256=hashes[split + ".packet.json"],
                        reviewer="SYNTHETIC UNIT TEST, NOT HUMAN",
                        family_grouping_reviewed=True,
                        family_answers={},
                        independent_reviewer=split == "test",
                    )
                    for query in value["queries"]:
                        for i, label in enumerate(query["judgments"]):
                            label["grade"] = 3 if i == 0 else 0
                    file = root / (split + "-review.json")
                    q.dump(file, value)
                    q.import_review(file)

                submit("train")
                submit("validation")
                q.freeze()
                # An unreadable final-test review is not needed by training.
                model = root / "models/v4/run"
                result = q.train(model)
                self.assertFalse(result["test_evaluated"])
                self.assertFalse((data / "frozen/test.json").exists())
                submit("test")
                q.seal(model)
                report = q.test(model)
                self.assertEqual(report["preselected"], result["selected"])
                with self.assertRaisesRegex(ValueError, "already accessed"):
                    q.test(model)
                record = q.activate(model)
                active = q.QualityModel(FakeIndex(), record)
                self.assertEqual(active.metadata["id"], result["selected"])
                self.assertTrue(active.rank(GoalProfile(goal_text="Fixture")))
                wrong = FakeIndex()
                wrong.report["corpus_sha256"] = "WRONG"
                with self.assertRaisesRegex(ValueError, "incompatible"):
                    q.QualityModel(wrong, record)
