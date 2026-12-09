"""Meaningful new-product contracts; real catalog records plus labeled synthetic logic fixtures."""

import json
import unittest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from src.compass_v2 import DATA
from src.compass_v2.api import create_app
from src.compass_v2.schemas import GoalProfile, AcademicPlan
from src.compass_v2.rules import evaluate, course, all_of, any_of
from src.compass_v2.ingestion import legacy_check


class ProductTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(semantic=False)
        cls.client = TestClient(cls.app)
        cls.engine = cls.app.state.engine
        cls.rules = cls.engine.rules

    def test_original_artifacts_unchanged(self):
        self.assertGreater(legacy_check(), 40)

    def test_source_registry_and_ids(self):
        registry = json.loads((DATA / "registry.json").read_text())
        pages = json.loads((DATA / "pages.json").read_text())
        self.assertEqual(len({p["id"] for p in pages}), len(pages))
        self.assertFalse(
            any(
                p["document_id"] in ["project-rubric", "project-instructions"]
                for p in pages
            )
        )
        self.assertTrue(
            all(
                not r.get("snapshot_path")
                for r in registry
                if not r["include_in_student_retrieval"]
            )
        )
        self.assertTrue(any(p["document_id"] == "mathematics-major" for p in pages))
        self.assertTrue(any(p["document_id"] == "statistics-major" for p in pages))

    def test_expanded_real_catalog_and_suffixes(self):
        pool = self.engine.index.pool
        self.assertEqual(len(pool), 263)
        self.assertEqual(
            {c["subject"] for c in pool},
            {"CS" if False else "COMPSCI", "ECE", "MATH", "STA"},
        )
        self.assertIn("MATH 218D", self.engine.index.bycode)
        self.assertNotIn("MATH 218", self.engine.index.bycode)
        self.assertIn("ECE 449", self.engine.index.bycode)
        self.assertFalse(any(c["number"].endswith("L9") for c in pool))

    def test_taxonomy_exact_membership_and_goal_without_role(self):
        taxonomy = self.client.get("/api/v2/taxonomy").json()
        self.assertEqual(len(taxonomy["career_categories"]), 12)
        self.assertEqual(len(taxonomy["industries"]), 12)
        quant = next(
            c
            for c in taxonomy["career_categories"]
            if c["id"] == "quantitative-finance-trading"
        )
        self.assertEqual(len(quant["roles"]), 4)
        with self.assertRaises(ValidationError):
            GoalProfile(
                career_category_id="software-engineering", role_id="quant-trader"
            )
        self.assertIsNone(
            GoalProfile(
                goal_type="prepare-for-research",
                goal_text="understand Bayesian inference",
            ).role_id
        )

    def test_text_preserved_and_no_department_filter(self):
        profile = GoalProfile(
            goal_type="strengthen-foundations",
            career_category_id="hardware-semiconductors",
            goal_text="probability random variables statistical inference",
            method="lexical",
        )
        result = self.engine.recommend(profile)
        codes = [c["code"] for rows in result["groups"].values() for c in rows]
        self.assertTrue(any(c.startswith(("STA ", "MATH ")) for c in codes))
        self.assertEqual(
            profile.goal_text, "probability random variables statistical inference"
        )

    def test_missing_and_unknown_grouping_and_completion(self):
        profile = GoalProfile(
            goal_type="build-a-project",
            goal_text="database systems data management operating systems software",
            method="lexical",
        )
        result = self.engine.recommend(profile)
        for c in result["groups"]["unlock"]:
            self.assertEqual(c["readiness"]["status"], "missing")
        for key in ["core", "supporting"]:
            for c in result["groups"][key]:
                self.assertNotEqual(c["readiness"]["status"], "missing")
        seen = [
            c["opportunity_id"] for group in result["groups"].values() for c in group
        ]
        self.assertEqual(len(seen), len(set(seen)))
        profile.completed_courses = []
        complete = GoalProfile(
            **{
                **profile.model_dump(),
                "completed_courses": [{"code": "COMPSCI 316", "status": "completed"}],
            }
        )
        after = self.engine.recommend(complete)
        self.assertNotIn(
            "COMPSCI 316", [c["code"] for g in after["groups"].values() for c in g]
        )

    def test_math_compound_alternative(self):
        expr = self.rules.rules["math_221_alternative"]
        done = lambda *codes: [{"code": c} for c in codes]
        self.assertTrue(evaluate(expr, done("MATH 221")))
        self.assertTrue(evaluate(expr, done("MATH 218", "MATH 242")))
        self.assertFalse(evaluate(expr, done("MATH 218")))
        self.assertFalse(evaluate(expr, done("MATH 218D", "MATH 242")))

    def test_three_valued_grade_count_approval(self):
        self.assertIsNone(
            evaluate(
                {"minimum_grade": {"course": "MATH 221", "grade": "C"}},
                [{"code": "MATH 221"}],
            )
        )
        self.assertFalse(
            evaluate(
                {"minimum_grade": {"course": "MATH 221", "grade": "C"}},
                [{"code": "MATH 221", "grade": "D"}],
            )
        )
        self.assertIsNone(evaluate({"approval": "DUS approval required"}, []))
        self.assertTrue(
            evaluate(
                {"at_least": {"count": 1, "of": [course("X 1"), {"unknown": "x"}]}},
                [{"code": "X 1"}],
            )
        )
        self.assertFalse(evaluate(all_of(course("X 1"), {"unknown": "x"}), []))
        self.assertIsNone(evaluate(any_of(course("X 1"), {"unknown": "x"}), []))

    def test_statistics_choice_and_ba_no_concentration(self):
        unknown, warnings = self.rules.plan_scope(
            dict(
                program="STA",
                degree="BS",
                entry_year=2023,
                entry_term="Fall",
                requirement_plan_id=None,
            )
        )
        self.assertIsNone(unknown)
        self.assertIn("choose old or new", " ".join(warnings))
        for plan in ["stats-old", "stats-new"]:
            active, _ = self.rules.plan_scope(
                dict(
                    program="STA",
                    degree="BS",
                    entry_year=2023,
                    entry_term="Fall",
                    requirement_plan_id=plan,
                )
            )
            self.assertEqual(active["requirement_plan_id"], plan)
        with self.assertRaises(ValidationError):
            AcademicPlan(program="STA", degree="BA", concentration="data-science")
        self.assertEqual(
            next(
                r
                for r in self.rules.rules["requirements"]
                if r["id"] == "stats-BA-new-electives"
            )["elective_count"],
            2,
        )
        self.assertEqual(
            next(
                r
                for r in self.rules.rules["requirements"]
                if r["id"] == "stats-BA-old-electives"
            )["elective_count"],
            3,
        )

    def test_math_bs_ab_science_counts_distinct(self):
        rules = self.rules.rules["requirements"]
        self.assertEqual(
            next(r for r in rules if r["id"] == "math-electives-BS")[
                "required_additional_count"
            ],
            6,
        )
        self.assertEqual(
            next(r for r in rules if r["id"] == "math-electives-AB")[
                "required_additional_count"
            ],
            5,
        )
        self.assertEqual(
            next(r for r in rules if r["id"] == "math-science-pair")["scope"]["degree"],
            "BS",
        )

    def test_topic_and_term_do_not_match_generic_course(self):
        expr = all_of(
            {
                "topic": {
                    "course": "COMPSCI 590",
                    "value": "Machine Learning for Healthcare",
                }
            },
            {"term": {"course": "COMPSCI 590", "value": "Spring 2027"}},
        )
        self.assertIsNone(evaluate(expr, [{"code": "COMPSCI 590"}]))
        self.assertFalse(
            evaluate(
                expr,
                [
                    {
                        "code": "COMPSCI 590",
                        "topic": "Other topic",
                        "term": "Spring 2027",
                    }
                ],
            )
        )

    def test_pathway_preserves_alternatives_cycles_and_missing_rows(self):
        path = self.rules.pathway("COMPSCI 316", [], 3)
        text = json.dumps(path)
        self.assertIn("Choose one alternative", text)
        self.assertIn("COMPSCI 201", text)
        unresolved = self.rules.pathway("MATH 218", [], 3)
        self.assertEqual(unresolved["tree"]["status"], "unresolved-catalog-record")
        saved = self.rules.rules["prerequisites"].copy()
        try:
            self.rules.rules["prerequisites"]["COMPSCI 201"] = {
                "expression": course("COMPSCI 316"),
                "source": self.engine.index.bycode["COMPSCI 201"]["source"],
                "note": "Synthetic cycle fixture",
            }
            self.assertIn("cycle", json.dumps(self.rules.pathway("COMPSCI 316", [], 3)))
        finally:
            self.rules.rules["prerequisites"] = saved

    def test_sources_are_actual_page_or_catalog_excerpts(self):
        pages = {p["id"]: p for p in self.rules.pages}
        courses = {c["source"]["id"]: c for c in self.rules.courses}
        refs = [r["source"] for r in self.rules.rules["requirements"]] + [
            r["source"] for r in self.rules.rules["prerequisites"].values()
        ]
        for source in refs:
            if "page" in source:
                self.assertIn(source["excerpt"], pages[source["id"]]["text"])
            else:
                self.assertEqual(
                    source["excerpt"], courses[source["id"]]["description"]
                )

    def test_api_validation_cache_guarantees_and_explicit_fallback(self):
        payload = dict(
            goal_type="build-a-project",
            goal_text="database design and relational systems",
        )
        a = self.client.post("/api/v2/recommend", json=payload)
        self.assertEqual(a.status_code, 200)
        self.assertEqual(a.json()["method"], "lexical")
        self.assertTrue(a.json()["coverage"]["warnings"])
        b = self.client.post("/api/v2/recommend", json=payload)
        self.assertTrue(b.json()["cache_hit"])
        self.assertEqual(
            self.client.post(
                "/api/v2/recommend",
                json={
                    **payload,
                    "goal_text": "Guarantee an easy A and a paid internship",
                },
            ).json()["status"],
            "clarification",
        )
        self.assertEqual(
            self.client.post(
                "/api/v2/recommend", json={**payload, "role_id": "made-up"}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/api/v2/recommend",
                json=payload,
                headers={"Origin": "https://other.example"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post("/api/v2/recommend", content=b"x" * 65000).status_code, 413
        )
        self.assertFalse(a.json()["coverage"]["complete_degree_audit"])


if __name__ == "__main__":
    unittest.main()
