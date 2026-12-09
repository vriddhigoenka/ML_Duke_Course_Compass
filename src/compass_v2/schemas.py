"""Typed public v2 contracts. AI-generated; extra fields rejected, exact codes preserved."""

import json
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from . import CONFIG

TAXONOMY = json.loads((CONFIG / "career_taxonomy.json").read_text())
CATEGORIES = {c["id"]: c for c in TAXONOMY["career_categories"]}
INDUSTRIES = {c["id"]: c for c in TAXONOMY["industries"]}


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Completion(Contract):
    code: str = Field(max_length=40)
    status: Literal["completed", "in-progress"] = "completed"
    grade: str | None = Field(default=None, max_length=4)
    term: str | None = Field(default=None, max_length=40)
    topic: str | None = Field(default=None, max_length=150)

    @field_validator("code")
    @classmethod
    def exact_code(cls, value):
        value = " ".join(value.upper().split())
        if not re.fullmatch(r"[A-Z]+ [0-9][A-Z0-9-]*", value):
            raise ValueError(
                "Use an exact course code, preserving suffixes, e.g. COMPSCI 250D"
            )
        return value


class AcademicPlan(Contract):
    program: Literal["CS", "ECE", "MATH", "STA"]
    degree: Literal["BS", "BA", "AB", "BSE"]
    concentration: Literal["mathematical-statistics", "data-science"] | None = None
    entry_year: int | None = Field(default=None, ge=1950, le=2100)
    entry_term: Literal["Fall", "Spring", "Summer"] | None = None
    requirement_plan_id: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def degree_rules(self):
        if self.program == "STA" and self.degree == "BA" and self.concentration:
            raise ValueError("Statistics BA has no concentrations")
        if self.concentration and not (self.program == "STA" and self.degree == "BS"):
            raise ValueError(
                "Concentrations currently supported only for Statistics BS"
            )
        return self


class Preferences(Contract):
    term: Literal["Fall", "Spring", "Summer"] | None = None
    allow_graduate_courses: bool = False


class GoalProfile(Contract):
    goal_type: Literal[
        "explore-a-career",
        "build-a-project",
        "prepare-for-research",
        "strengthen-foundations",
    ] = "strengthen-foundations"
    career_category_id: str | None = None
    role_id: str | None = None
    industry_id: str | None = None
    goal_text: str = Field(default="", max_length=3000)
    completed_courses: list[Completion] = Field(default_factory=list, max_length=500)
    academic_plans: list[AcademicPlan] = Field(default_factory=list, max_length=4)
    preferences: Preferences = Field(default_factory=Preferences)
    method: Literal["lexical", "semantic", "hybrid", "learned", "selected"] = "hybrid"
    limit: int = Field(default=12, ge=1, le=24)

    @model_validator(mode="after")
    def context_membership(self):
        self.goal_text = " ".join(self.goal_text.split())
        if self.career_category_id and self.career_category_id not in CATEGORIES:
            raise ValueError("Unknown career category")
        if self.role_id and (
            not self.career_category_id
            or self.role_id
            not in {r["id"] for r in CATEGORIES[self.career_category_id]["roles"]}
        ):
            raise ValueError("Role must belong to the selected career category")
        if self.industry_id and self.industry_id not in INDUSTRIES:
            raise ValueError("Unknown industry id")
        if len({c.code for c in self.completed_courses}) != len(self.completed_courses):
            raise ValueError("Duplicate completed course code")
        return self


class CompareRequest(GoalProfile):
    course_ids: list[str] = Field(min_length=1, max_length=4)


class PathwayRequest(Contract):
    course_code: str
    completed_courses: list[Completion] = Field(default_factory=list, max_length=500)
    max_depth: int = Field(default=3, ge=1, le=3)


class Feedback(Contract):
    course_id: str
    displayed_course_ids: list[str] = Field(min_length=1, max_length=24)
    rating: Literal["useful", "not-useful", "unsure"]
    comment: str = Field(default="", max_length=1000)
    corpus_sha256: str


class RecommendationResponse(Contract):
    status: Literal["ok", "clarification", "limited-coverage"]
    message: str
    groups: dict[str, list[dict]]
    coverage: dict
    versions: dict
    timing_ms: dict
    method: str
    cache_hit: bool = False
    context: dict
