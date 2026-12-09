"""Synthetic math fixtures and real ungraded-packet isolation; not ML quality evidence."""

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import torch
from sklearn.preprocessing import StandardScaler
from src.compass_v2 import ROOT
from src.compass_v2 import review
from src.compass_v2.ml import (
    Network,
    masked_bce,
    preference_pairs,
    pairwise_loss,
    development,
    export_rank,
    RankBundle,
    FEATURES,
)
from src.compass_v2.evaluation import bootstrap_by_family, final_test


class LearningGateTests(unittest.TestCase):
    def test_packets_start_unknown_and_families_never_cross(self):
        families = []
        queries = []
        for split in ["train", "validation", "test"]:
            packet = review.packet("relevance", split)
            families.append({q["family_id"] for q in packet["queries"]})
            queries.extend(packet["queries"])
            self.assertTrue(
                all(
                    j["grade"] is None
                    for q in packet["queries"]
                    for j in q["judgments"]
                )
            )
        self.assertEqual(len(queries), 240)
        self.assertEqual(sum(len(q["judgments"]) for q in queries), 2880)
        for i in range(3):
            for j in range(i):
                self.assertFalse(families[i] & families[j])
        course_groups = []
        for split in ["train", "validation", "test"]:
            p = review.packet("skills", split)
            course_groups.append({c["opportunity_id"] for c in p["courses"]})
            self.assertTrue(
                all(v is None for c in p["courses"] for v in c["labels"].values())
            )
        for i in range(3):
            for j in range(i):
                self.assertFalse(course_groups[i] & course_groups[j])

    def test_masked_loss_does_not_learn_unjudged_entries(self):
        logits = torch.tensor([[1.0, -2.0]], requires_grad=True)
        known = torch.tensor([[True, False]])
        loss = masked_bce(logits, torch.tensor([[1.0, float("nan")]]), known)
        loss.backward()
        self.assertEqual(float(logits.grad[0, 1]), 0.0)
        self.assertNotEqual(float(logits.grad[0, 0]), 0.0)
        with self.assertRaises(ValueError):
            masked_bce(logits, torch.zeros_like(logits), torch.zeros_like(known))

    def test_pairwise_loss_ignores_ties_and_pushes_correct_order(self):
        self.assertEqual(preference_pairs([3, 3, np.nan, 0]), [(0, 3), (1, 3)])
        scores = torch.tensor([0.0, 0.0], requires_grad=True)
        loss = pairwise_loss(scores, [(0, 1)])
        loss.backward()
        self.assertLess(float(scores.grad[0]), 0.0)
        self.assertGreater(float(scores.grad[1]), 0.0)
        self.assertLess(
            float(pairwise_loss(torch.tensor([2.0, -1.0]), [(0, 1)])),
            float(loss.detach()),
        )

    def test_training_blocked_before_actual_reviews(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Actual reviews"):
                development("relevance", tmp)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Freeze model selection"):
                final_test(tmp)

    def test_development_loader_never_reads_test_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            hashes = {}
            for split in ["train", "validation"]:
                path = folder / f"relevance-{split}.json"
                path.write_text(json.dumps({"queries": [], "split": split}))
                hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            (folder / "relevance-test.json").write_text(
                "SENTINEL: NOT VALID JSON; MUST NOT BE OPENED"
            )
            (folder / "manifest.json").write_text(json.dumps({"hashes": hashes}))
            train, val, _ = development("relevance", folder)
            self.assertEqual(train["split"], "train")
            self.assertEqual(val["split"], "validation")

    def test_review_import_validates_scope_and_never_invents_grades(self):
        p = review.packet("relevance", "train")
        submission = dict(
            task="relevance",
            split="train",
            corpus_sha256=p["corpus_sha256"],
            reviewer={
                "name": "Synthetic unit-test fixture, not an actual reviewer",
                "role": "Fixture",
            },
            queries=[
                dict(
                    id=q["id"],
                    judgments=[
                        dict(course_id=j["course_id"], grade=None)
                        for j in q["judgments"]
                    ],
                )
                for q in p["queries"]
            ],
        )
        with (
            tempfile.TemporaryDirectory(dir=ROOT) as tmp,
            patch.object(review, "REVIEWS", Path(tmp)),
        ):
            submission["queries"][0]["judgments"][0]["grade"] = 2
            result = review.import_review(submission)
            self.assertEqual(result["counts"]["reviewed"], 1)
            # Use a writable root-relative test temp for immutable review path handling below.
        bad = copy.deepcopy(submission)
        bad["split"] = "test"
        with self.assertRaises(ValueError):
            review.import_review(bad)
        bad = copy.deepcopy(submission)
        bad["reviewer"] = None
        with self.assertRaisesRegex(ValueError, "reviewer"):
            review.import_review(bad)

    def test_exported_network_matches_torch_and_rejects_wrong_schema(self):
        torch.manual_seed(42)
        net = Network(10, 1, [8, 4], 0.0)
        net.eval()
        x = np.arange(80, dtype=np.float32).reshape(8, 10) / 20
        scaler = StandardScaler().fit(x)
        result = dict(config={"hidden": [8, 4]})
        index = SimpleNamespace(report={"corpus_sha256": "synthetic-corpus"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "weights.npz"
            metadata = export_rank(path, net, scaler, result, index)
            model = RankBundle(path, metadata, "synthetic-corpus")
            with torch.no_grad():
                expected = (
                    net(torch.tensor(scaler.transform(x), dtype=torch.float32))
                    .numpy()
                    .ravel()
                )
            np.testing.assert_allclose(model.score(x), expected, rtol=1e-5, atol=1e-6)
            with self.assertRaises(ValueError):
                RankBundle(
                    path,
                    {**metadata, "feature_names": list(reversed(FEATURES))},
                    "synthetic-corpus",
                )
            with self.assertRaises(ValueError):
                RankBundle(path, metadata, "a-different-corpus")

    def test_bootstrap_units_are_families(self):
        result = bootstrap_by_family(
            [
                {"family": "a", "ndcg": 0.4},
                {"family": "a", "ndcg": 0.6},
                {"family": "b", "ndcg": 0.8},
            ],
            repetitions=50,
        )
        self.assertEqual(result["independent_units"], 2)
        self.assertAlmostEqual(result["ndcg_mean"], 0.65)


if __name__ == "__main__":
    unittest.main()
