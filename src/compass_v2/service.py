"""Working recommendation service: independent goal relevance and academic checks.

AI-generated. Initial grouping/context rules are explicitly provisional baselines.
No unreviewed dataset is represented as trained or evaluated.
"""

import copy
import hashlib
import json
import re
import time
from collections import OrderedDict
from src.explanations import explain
from . import CONFIG
from .retrieval import Index
from .rules import AcademicRules
from .registry import load_active

GROUPS = ["core", "supporting", "unlock"]


class Compass:
    def __init__(self, semantic=True):
        self.index = Index(semantic)
        self.rules = AcademicRules()
        self.cache = OrderedDict()
        self.taxonomy_hash = hashlib.sha256(
            (CONFIG / "career_taxonomy.json").read_bytes()
        ).hexdigest()
        self.rules_hash = hashlib.sha256(
            json.dumps(self.rules.rules, sort_keys=True).encode()
        ).hexdigest()
        self.skills_hash = hashlib.sha256(
            (CONFIG / "skills.json").read_bytes()
        ).hexdigest()
        self.active, self.active_error = load_active(self.index)

    def versions(self):
        return dict(
            api="v2",
            corpus=self.index.report["corpus_sha256"],
            taxonomy=self.taxonomy_hash,
            rules=self.rules_hash,
            ranker=getattr(
                self.active,
                "version",
                self.active.metadata.get("weights_sha256", self.active.metadata["id"]),
            )
            if self.active
            else "goal-first-retrieval-baseline-1",
            skills=self.skills_hash,
        )

    def coverage(self, profile):
        warnings = []
        active = []
        for plan in profile.academic_plans:
            scope, notes = self.rules.plan_scope(plan.model_dump())
            warnings.extend(notes)
            if scope:
                active.append(scope)
        return dict(
            catalog=self.index.report["total_records"],
            eligible=self.index.report["recommendation_candidates"],
            programs=["CS", "ECE", "MATH", "STA"],
            prerequisite_rules=len(self.rules.rules["prerequisites"]),
            active_academic_plans=active,
            warnings=list(dict.fromkeys(warnings)),
            complete_degree_audit=False,
            live_offerings_verified=False,
            notes=[
                "Academic mappings are selected source-backed checks, not official clearance.",
                "No cross-major double-counting, credit/grade totals or graduation percentage.",
                "Exact catalog text duplicates are grouped only for display; degree equivalence is not inferred.",
                "Core skills is goal relevance, not an official degree-core designation.",
            ],
        )

    def course_item(self, c, profile):
        completions = [x.model_dump() for x in profile.completed_courses]
        plans = [x.model_dump() for x in profile.academic_plans]
        ready = self.rules.readiness(c, completions)
        matches, warnings = self.rules.degree_matches(c["code"], plans, completions)
        evidence = explain(c, profile.goal_text, use_api=False)
        return dict(
            course_id=c["id"],
            opportunity_id=c["opportunity_id"],
            code=c["code"],
            title=c["title"],
            subject=c["subject"],
            description=c["description"],
            readiness=ready,
            missing_conditions=ready["missing_conditions"],
            requirement_matches=matches,
            offering_status=dict(
                typical=c["typical"],
                verified=False,
                note="Typical offering only; not current enrollment availability.",
            ),
            evidence_refs=[c["source"]],
            evidence_quote=evidence["quote"],
            coverage_warnings=warnings,
        )

    def recommend(self, profile):
        started = time.perf_counter()
        key = json.dumps(
            dict(profile=profile.model_dump(), versions=self.versions()), sort_keys=True
        )
        if key in self.cache:
            cached = copy.deepcopy(self.cache[key])
            self.cache.move_to_end(key)
            cached["cache_hit"] = True
            cached["timing_ms"] = {
                "total_server": round((time.perf_counter() - started) * 1000, 2)
            }
            return cached
        output = dict(
            status="ok",
            message="Ranked around your words; role and industry supply bounded optional context.",
            groups={g: [] for g in GROUPS},
            coverage=self.coverage(profile),
            versions=self.versions(),
            timing_ms={},
            method=profile.method,
            cache_hit=False,
            context=dict(
                goal_type=profile.goal_type,
                career_category_id=profile.career_category_id,
                role_id=profile.role_id,
                industry_id=profile.industry_id,
                free_text_primary=True,
                context_policy="Fixed provisional role/industry signals; not learned or validated.",
            ),
        )
        text = profile.goal_text
        if not text or len(re.sub(r"\W", "", text)) < 8:
            output.update(
                status="clarification",
                message="Describe a skill, project or research question in your own words. A career selection is optional for project, research and foundations goals.",
            )
        elif profile.goal_type == "explore-a-career" and not profile.career_category_id:
            output.update(
                status="clarification",
                message="Choose a career category, or switch to a project, research or foundations goal without a career selection.",
            )
        elif re.search(
            r"guarantee|easy\s+a\b|no homework|paid internship|guaranteed job|diagnos|prescrib",
            text,
            re.I,
        ):
            output.update(
                status="clarification",
                message="This catalog cannot verify grades, job guarantees, medical decisions or enrollment outcomes. Rephrase this as skills you want to learn.",
            )
        else:
            if profile.method in ["learned", "selected"]:
                if self.active is None:
                    raise ValueError(
                        "No compatible reviewed/trained/evaluated model is active. Choose an explicit retrieval baseline."
                    )
                ranked = self.active.rank(profile)
                trained = getattr(self.active, "trained", True)
                if profile.method == "learned" and not trained:
                    raise ValueError(
                        "The reviewed winner is a retrieval baseline; use Reviewed selection."
                    )
                output["message"] = (
                    "Ranked by the selected relevance model using your goal and optional context."
                )
                output["context"]["context_policy"] = (
                    "Role/industry features scored by the validation-selected ranker; "
                    "no fixed context bonus is added after learned scoring."
                )
                timings = {}
                method = "learned" if trained else self.active.metadata["method"]
                output["context"]["selected_model_id"] = self.active.metadata["id"]
                if not trained:
                    output["message"] = (
                        "Using reviewed retrieval selection: "
                        + self.active.metadata["id"]
                    )
                    output["context"]["context_policy"] = (
                        "Fixed context settings from validation selection; no learned ranker is used."
                    )
                fallback = None
            else:
                ranked, timings, method, fallback = self.index.rank(profile)
            output["method"] = method
            output["timing_ms"] = timings
            if fallback:
                output["coverage"]["warnings"].append(fallback)
            used = set()
            selected = []
            for row in ranked:
                c = row["course"]
                if c["opportunity_id"] in used:
                    continue
                used.add(c["opportunity_id"])
                selected.append(row)
                if len(selected) >= profile.limit:
                    break
            for rank, row in enumerate(selected):
                item = self.course_item(row["course"], profile)
                tier = "core" if rank < 5 else "supporting"
                group = "unlock" if item["readiness"]["status"] == "missing" else tier
                item.update(
                    relevance_tier=tier,
                    display_group=group,
                    matched_skills=row["topics"],
                    internal_score=row["score"],
                    score_meaning=(
                        "Learned relevance logit; not a calibrated probability"
                        if method == "learned"
                        else "Uncalibrated baseline relevance ordering; not probability"
                    ),
                    grouping_basis="Provisional goal-ranking tier; no learned core/support label",
                )
                output["groups"][group].append(item)
            if not selected:
                output.update(
                    status="limited-coverage",
                    message="No supported match was found in this limited catalog. Try a more specific learning goal. This coverage decision is a provisional heuristic, not calibrated uncertainty.",
                )
        output["timing_ms"]["total_server"] = round(
            (time.perf_counter() - started) * 1000, 2
        )
        self.cache[key] = copy.deepcopy(output)
        while len(self.cache) > 128:
            self.cache.popitem(last=False)
        return output

    def compare(self, profile, ids):
        if any(id not in self.index.byid for id in ids):
            raise ValueError("Unknown course identity")
        return dict(
            courses=[self.course_item(self.index.byid[id], profile) for id in ids],
            versions=self.versions(),
            coverage=self.coverage(profile),
        )
