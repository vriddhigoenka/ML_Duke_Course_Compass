"""Source-scoped three-valued academic checks and bounded AND/OR pathways.

AI-curated source rules; selected pages visually checked, not advisor validation.
Degree admission/major requirements never become course enrollment prerequisites.
"""

import json
import re
from . import ROOT, DATA, VERSION
from .ingestion import dump

LABELS = {
    "satisfied": "Appears satisfied",
    "missing": "Known prerequisites missing",
    "unknown": "Needs verification",
}
GRADE_ORDER = {
    x: i
    for i, x in enumerate(
        ["F", "D-", "D", "D+", "C-", "C", "C+", "B-", "B", "B+", "A-", "A", "A+"]
    )
}


def course(code):
    return {"course": code}


def all_of(*nodes):
    return {"all": list(nodes)}


def any_of(*nodes):
    return {"any": list(nodes)}


def choices(*codes):
    return any_of(*(course(c) for c in codes))


def completion_map(completions):
    return {
        c["code"]: c for c in completions if c.get("status", "completed") == "completed"
    }


def evaluate(node, completions, context=None):
    """True/False/None; unsupported conditions remain None. No global aliases."""
    done = completion_map(completions)
    context = context or {}
    if "course" in node:
        return node["course"] in done
    if "all" in node:
        values = [evaluate(n, completions, context) for n in node["all"]]
        return False if False in values else None if None in values else True
    if "any" in node:
        values = [evaluate(n, completions, context) for n in node["any"]]
        return True if True in values else None if None in values else False
    if "at_least" in node:
        cfg = node["at_least"]
        values = [evaluate(n, completions, context) for n in cfg["of"]]
        yes = sum(v is True for v in values)
        unknown = sum(v is None for v in values)
        return (
            True
            if yes >= cfg["count"]
            else False
            if yes + unknown < cfg["count"]
            else None
        )
    if "minimum_grade" in node:
        spec = node["minimum_grade"]
        c = done.get(spec["course"])
        if c is None:
            return False
        grade = c.get("grade")
        minimum = spec["grade"]
        return (
            None
            if grade not in GRADE_ORDER or minimum not in GRADE_ORDER
            else GRADE_ORDER[grade] >= GRADE_ORDER[minimum]
        )
    if "topic" in node or "term" in node:
        # A completed generic course does not establish its offering topic/term.
        key = "topic" if "topic" in node else "term"
        spec = node[key]
        c = done.get(spec["course"])
        if c is None:
            return False
        actual = c.get(key)
        return None if actual is None else actual == spec["value"]
    if "subject_level" in node:
        spec = node["subject_level"]
        return any(
            c.startswith(spec["subject"] + " ")
            and (m := re.match(r"\d+", c.split(" ", 1)[1]))
            and int(m.group()) >= spec["minimum"]
            for c in done
        )
    return None


def describe(node):
    if "course" in node:
        return node["course"]
    if "all" in node:
        return "(" + " AND ".join(describe(x) for x in node["all"]) + ")"
    if "any" in node:
        return "(" + " OR ".join(describe(x) for x in node["any"]) + ")"
    if "at_least" in node:
        return f"At least {node['at_least']['count']} of: " + ", ".join(
            describe(x) for x in node["at_least"]["of"]
        )
    if "minimum_grade" in node:
        return f"{node['minimum_grade']['course']} grade {node['minimum_grade']['grade']} or better"
    if "topic" in node or "term" in node:
        spec = node.get("topic", node.get("term"))
        return spec["course"] + " with verified " + spec["value"]
    if "subject_level" in node:
        return spec_text(node["subject_level"])
    return node.get("unknown", node.get("approval", "Unimplemented condition"))


def spec_text(spec):
    return f"A completed {spec['subject']} course at level {spec['minimum']} or above"


def referenced_codes(node):
    if "course" in node:
        return {node["course"]}
    if "minimum_grade" in node:
        return {node["minimum_grade"]["course"]}
    if "topic" in node or "term" in node:
        return {node.get("topic", node.get("term"))["course"]}
    if "all" in node or "any" in node:
        return set().union(
            *(referenced_codes(n) for n in node.get("all", node.get("any", [])))
        )
    if "at_least" in node:
        return set().union(*(referenced_codes(n) for n in node["at_least"]["of"]))
    return set()


class AcademicRules:
    def __init__(self):
        self.pages = json.loads((DATA / "pages.json").read_text())
        self.courses = json.loads((DATA / "courses.json").read_text())
        self.bycode = {c["code"]: c for c in self.courses}
        self.rules = self.build()

    def evidence(self, doc, page, needle=""):
        p = next(p for p in self.pages if p["document_id"] == doc and p["page"] == page)
        text = p["text"]
        pos = text.find(needle) if needle else 0
        if pos < 0:
            raise ValueError(f"Source evidence phrase missing: {doc} p{page} {needle}")
        start = max(0, pos - 80)
        end = min(len(text), pos + max(400, len(needle)))
        return dict(
            id=p["id"],
            document_id=doc,
            version=p["version"],
            filename=p["filename"],
            page=page,
            url=p["url"],
            excerpt=text[start:end],
        )

    def old_source(self, source):
        if "row" in source:
            c = next(c for c in self.courses if c["source"]["row"] == source["row"])
            return c["source"]
        doc = (
            "cs-bs-original"
            if source["filename"].startswith("Bachelor")
            else "ece-handbook"
        )
        return self.evidence(doc, source["page"])

    def build(self):
        old = json.loads((ROOT / "data/processed/rules.json").read_text())

        def convert(n):
            if isinstance(n, str):
                return course(n)
            return {
                k: [convert(x) for x in v] if isinstance(v, list) else v
                for k, v in n.items()
            }

        prereq = {
            code: dict(
                expression=convert(r["tree"]),
                source=self.old_source(r["source"]),
                note=r.get("note", ""),
                review_state="AI-curated source check; not advisor validated",
            )
            for code, r in old["prerequisites"].items()
        }
        for code, expr in [
            ("STA 402L", all_of(course("STA 221L"), course("STA 332"))),
            ("STA 440L", choices("STA 360L", "STA 402L")),
            (
                "STA 323L",
                any_of(
                    choices("STA 198CNL", "STA 198L", "STA 199CCL", "STA 199L"),
                    {"subject_level": {"subject": "STA", "minimum": 200}},
                ),
            ),
        ]:
            prereq[code] = dict(
                expression=expr,
                source=self.bycode[code]["source"],
                note="Other restrictions in the full catalog description still need review.",
                review_state="AI-curated exact catalog condition",
            )
        requirements = []

        def add(id, title, expr, scope, source, **extra):
            requirements.append(
                dict(
                    id=id,
                    title=title,
                    expression=expr,
                    scope=scope,
                    source=source,
                    review_state="AI-curated; source page visually checked; not advisor validated",
                    **extra,
                )
            )

        for r in old["requirements"]:
            if r["program"] != "CS":
                add(
                    r["id"],
                    r["title"],
                    choices(*r["courses"]),
                    dict(
                        program="ECE",
                        degree="BSE",
                        min_year=r["min_year"],
                        max_year=r["max_year"],
                    ),
                    self.old_source(r["source"]),
                )
        add(
            "cs-ai",
            "CS AI option",
            any_of(
                choices(
                    "COMPSCI 370",
                    "COMPSCI 570",
                    "COMPSCI 371",
                    "COMPSCI 671",
                    "COMPSCI 372",
                    "COMPSCI 526",
                    "COMPSCI 527",
                    "COMPSCI 575",
                ),
                all_of(
                    {
                        "topic": {
                            "course": "COMPSCI 590",
                            "value": "Machine Learning for Healthcare",
                        }
                    },
                    {"term": {"course": "COMPSCI 590", "value": "Spring 2027"}},
                ),
            ),
            dict(
                program="CS",
                degree="BS",
                entry_year=2026,
                entry_term="Fall",
                plan="cs-bs-2026",
            ),
            self.evidence("cs-bs-current", 2, "COMPSCI 590"),
        )
        systems = next(r for r in old["requirements"] if r["id"] == "cs-systems")
        add(
            "cs-systems",
            "CS systems option",
            choices(*systems["courses"]),
            dict(
                program="CS",
                degree="BS",
                entry_year=2026,
                entry_term="Fall",
                plan="cs-bs-2026",
            ),
            self.evidence("cs-bs-current", 2, "Systems Core Course"),
        )
        la = any_of(
            course("MATH 221"),
            all_of(course("MATH 218"), choices("MATH 240", "MATH 242", "MATH 245")),
        )
        for degree, additional in [("BS", 6), ("AB", 5)]:
            scope = dict(program="MATH", degree=degree, plan="math-current")
            add(
                "math-la-" + degree,
                "Math linear algebra and proof preparation",
                la,
                scope,
                self.evidence("mathematics-major", 1, "MATH 221"),
                note="MATH 218 is an exact source code; 218D and 218D-1 are not silently aliased. Current supplied Math snapshot; cohort applicability unverified.",
            )
            add(
                "math-algebra-" + degree,
                "Math algebra requirement",
                choices("MATH 401", "MATH 501"),
                scope,
                self.evidence("mathematics-major", 2, "MATH 401"),
            )
            add(
                "math-analysis-" + degree,
                "Math analysis requirement",
                choices("MATH 431", "MATH 531"),
                scope,
                self.evidence("mathematics-major", 2, "MATH 431"),
            )
            add(
                "math-electives-" + degree,
                f"Math additional courses ({additional})",
                {
                    "unknown": f"{additional} additional MATH courses numbered 226+; maximum three at 200 level, no S/U. BS also needs a listed breadth choice. Full count/grade/overlap audit is not implemented."
                },
                scope,
                self.evidence(
                    "mathematics-major", 2, "SIX" if degree == "BS" else "FIVE"
                ),
                required_additional_count=additional,
                maximum_200_level=3,
            )
            if degree == "BS":
                add(
                    "math-science-pair",
                    "Math BS selected science-pair alternatives",
                    any_of(
                        all_of(course("ECE 110L"), course("ECE 280L")),
                        all_of(
                            course("COMPSCI 330"), choices("COMPSCI 334", "COMPSCI 335")
                        ),
                        all_of(
                            choices("STA 210L", "STA 221L"),
                            choices("STA 325L", "STA 360L", "STA 402L"),
                        ),
                        {
                            "unknown": "Other Physics/Economics/Biology/Chemistry alternatives exist in the source; advanced substitutions need DUS approval."
                        },
                    ),
                    scope,
                    self.evidence("mathematics-major", 3, "Computer Science"),
                    note="Selected alternatives only; no science-pair requirement for AB.",
                )
        for degree in ["BS", "BA"]:
            for plan, page in [
                ("new", 2 if degree == "BS" else 4),
                ("old", 6 if degree == "BS" else 8),
            ]:
                scope = dict(program="STA", degree=degree, plan="stats-" + plan)
                regression = (
                    any_of(
                        course("STA 221L"),
                        all_of(course("STA 210L"), course("STA 211")),
                    )
                    if plan == "new"
                    else choices("STA 210L", "STA 221L")
                )
                for suffix, title, expr, needle in [
                    (
                        "regression",
                        "Statistics regression core",
                        regression,
                        "STA 221L" if plan == "new" else "STA 210L",
                    ),
                    (
                        "probability",
                        "Statistics probability core",
                        choices(
                            "STA 240L",
                            "STA 230",
                            "MATH 230",
                            "STA 230S",
                            "MATH 230S",
                            "STA 231",
                            "MATH 340",
                            "MATH 231",
                        ),
                        "STA 240L",
                    ),
                    (
                        "inference",
                        "Statistics inference core",
                        choices("STA 332", "MATH 343"),
                        "STA 332",
                    ),
                    (
                        "bayesian",
                        "Statistics Bayesian modeling core",
                        course("STA 402L"),
                        "STA 402L",
                    ),
                    (
                        "capstone",
                        "Statistics senior-year capstone",
                        all_of(
                            course("STA 440L"),
                            {"unknown": "Senior-year completion must be verified."},
                        ),
                        "STA 440L",
                    ),
                ]:
                    add(
                        f"stats-{degree}-{plan}-{suffix}",
                        title,
                        expr,
                        scope,
                        self.evidence(
                            "statistics-major",
                            9
                            if degree == "BA" and plan == "old" and suffix == "capstone"
                            else page,
                            needle,
                        ),
                    )
                if plan == "new":
                    add(
                        "stats-" + degree + "-computing",
                        "Statistics computing core",
                        course("STA 323L"),
                        scope,
                        self.evidence("statistics-major", page, "STA 323L"),
                    )
                electives = 3 if degree == "BS" or plan == "old" else 2
                add(
                    f"stats-{degree}-{plan}-electives",
                    f"Statistics electives ({electives})",
                    {
                        "unknown": f"{electives} qualifying statistics electives; content, independent-study limits and approvals need review."
                        + (
                            " Old BS additionally requires an approved applied elective."
                            if degree == "BS" and plan == "old"
                            else ""
                        )
                    },
                    scope,
                    self.evidence(
                        "statistics-major",
                        page if plan == "new" else 6 if degree == "BS" else 9,
                        "Electives"
                        if not (degree == "BA" and plan == "old")
                        else "Bachelor of Arts",
                    ),
                    elective_count=electives,
                )
                if degree == "BS":
                    for concentration, expr in [
                        (
                            "mathematical-statistics",
                            all_of(
                                course("MATH 221"),
                                choices("MATH 212", "MATH 219", "MATH 222"),
                                choices("MATH 431", "MATH 531"),
                            ),
                        ),
                        (
                            "data-science",
                            all_of(
                                choices("MATH 218", "MATH 221"),
                                {
                                    "unknown": "At least two concentration electives, one from the narrower subgroup; topic/approval conditions need review."
                                },
                            ),
                        ),
                    ]:
                        add(
                            f"stats-{plan}-{concentration}",
                            "Statistics " + concentration + " concentration",
                            expr,
                            dict(**scope, concentration=concentration),
                            self.evidence(
                                "statistics-major",
                                3 if plan == "new" else 7,
                                "Concentration in Mathematical Statistics"
                                if concentration == "mathematical-statistics"
                                else "Concentration in Data Science",
                            ),
                        )
        return dict(
            version=VERSION,
            prerequisites=prereq,
            requirements=requirements,
            math_221_alternative=la,
        )

    def readiness(self, c, completions):
        code = c["code"]
        r = self.rules["prerequisites"].get(code)
        if r:
            value = evaluate(r["expression"], completions)
            status = (
                "satisfied"
                if value is True
                else "missing"
                if value is False
                else "unknown"
            )
            return dict(
                status=status,
                label=LABELS[status],
                expression=r["expression"],
                detail=describe(r["expression"]) + ". " + r["note"],
                evidence_refs=[r["source"]],
                missing_conditions=self.missing(r["expression"], completions),
            )
        text = c["description"]
        condition = re.search(
            r"[^.]*?(?:pre.?requisit|co.?requisit|consent|permission|not open)[^.]*\.?",
            text,
            re.I,
        )
        return dict(
            status="unknown",
            label=LABELS["unknown"],
            expression={"unknown": "No complete curated course prerequisite rule"},
            detail=condition.group(0).strip()
            if condition
            else "No complete prerequisite rule is encoded. Absence of a condition is not verified eligibility.",
            evidence_refs=[c["source"]],
            missing_conditions=[],
        )

    def missing(self, node, completions):
        if evaluate(node, completions) is True:
            return []
        if "course" in node:
            return [{"course": node["course"]}]
        if "all" in node:
            return [
                dict(
                    all_required=[
                        self.missing(n, completions)
                        for n in node["all"]
                        if evaluate(n, completions) is not True
                    ]
                )
            ]
        if "any" in node:
            return [
                dict(alternatives=[self.missing(n, completions) for n in node["any"]])
            ]
        return [{"unknown": describe(node)}]

    def plan_scope(self, plan):
        p = plan.get("program")
        degree = plan.get("degree")
        year = plan.get("entry_year")
        term = plan.get("entry_term")
        selected = plan.get("requirement_plan_id")
        warnings = []
        if p == "STA":
            if degree == "BA" and plan.get("concentration"):
                return None, [
                    "Statistics BA has no concentrations. Choose BS for a concentration."
                ]
            if year is None:
                return None, [
                    "Statistics entry year is unknown; requirement-plan applicability needs review."
                ]
            if year >= 2024 and selected == "stats-old":
                return None, [
                    "Fall 2024 and later Statistics entrants must use new requirements."
                ]
            if year >= 2024 and term not in ["Fall", "Spring", "Summer"]:
                return None, [
                    "Entry term is unknown; confirm the Statistics requirement plan."
                ]
            if year == 2024 and term != "Fall":
                return None, [
                    "The source boundary is Fall 2024. Confirm the plan for earlier 2024 entry."
                ]
            if year < 2024 and selected not in ["stats-old", "stats-new"]:
                return None, [
                    "Pre-2024 Statistics students may choose old or new requirements. Select a plan."
                ]
            if year >= 2024:
                selected = selected or "stats-new"
        elif p == "CS":
            if (
                year != 2026
                or term != "Fall"
                or selected not in [None, "cs-bs-2026"]
                or degree != "BS"
            ):
                return None, [
                    "Only selected CS BS mappings for Fall 2026 entrants are supported."
                ]
            selected = "cs-bs-2026"
        elif p == "MATH":
            if degree not in ["BS", "AB"] or selected not in [None, "math-current"]:
                return None, [
                    "Choose Math BS or AB and the supplied current snapshot plan."
                ]
            selected = "math-current"
            warnings.append(
                "Math rules use the current supplied snapshot; historical cohort applicability is not established. No complete degree audit."
            )
        elif p == "ECE":
            if (
                year is None
                or not 2021 <= year <= 2024
                or degree != "BSE"
                or selected not in [None, "ece-legacy"]
            ):
                return None, [
                    "ECE coverage is limited to selected 2021–2024 BSE mappings; 2025 is ambiguous."
                ]
            selected = "ece-legacy"
        else:
            return None, [
                "Unsupported academic program; discovery is still cross-department."
            ]
        return {**plan, "requirement_plan_id": selected}, warnings

    def degree_matches(self, code, plans, completions):
        result = []
        warnings = []
        for plan in plans:
            active, notes = self.plan_scope(plan)
            warnings.extend(notes)
            if not active:
                continue
            for r in self.rules["requirements"]:
                scope = r["scope"]
                if (
                    scope["program"] != active["program"]
                    or scope["degree"] != active["degree"]
                ):
                    continue
                if scope.get("plan") and scope["plan"] != active["requirement_plan_id"]:
                    continue
                if scope.get("concentration") and scope["concentration"] != active.get(
                    "concentration"
                ):
                    continue
                if code not in referenced_codes(r["expression"]):
                    continue
                conditional = (
                    "topic" in json.dumps(r["expression"]) and code == "COMPSCI 590"
                )
                result.append(
                    dict(
                        id=r["id"],
                        title=r["title"],
                        scope=scope,
                        status="conditional"
                        if conditional
                        else "selected-source-match",
                        condition=describe(r["expression"]),
                        evidence_refs=[r["source"]],
                        note="Topic/term not established by a generic course record."
                        if conditional
                        else "Selected mapping, not a complete unit/grade/overlap audit.",
                    )
                )
        return result, list(dict.fromkeys(warnings))

    def pathway(self, code, completions, max_depth=3):
        def visit(code, depth, trail):
            source = self.bycode.get(code)
            if code in completion_map(completions):
                return dict(code=code, status="completed", children=[])
            if code in trail:
                return dict(
                    code=code,
                    status="cycle",
                    detail="Cycle detected; consult an advisor.",
                    children=[],
                )
            if source is None:
                return dict(
                    code=code,
                    status="unresolved-catalog-record",
                    detail="Referenced by a source rule, but no exact catalog row is available. No description inferred.",
                    children=[],
                )
            if depth >= max_depth:
                return dict(
                    code=code,
                    status="depth-limit",
                    detail="Path is bounded; deeper conditions need review.",
                    children=[],
                )
            ready = self.readiness(source, completions)

            def expand(node):
                if "course" in node:
                    return visit(node["course"], depth + 1, trail + [code])
                if "all" in node or "any" in node:
                    op = "all" if "all" in node else "any"
                    return dict(
                        type=op,
                        label="All required"
                        if op == "all"
                        else "Choose one alternative",
                        children=[expand(n) for n in node[op]],
                    )
                return dict(type="unknown", detail=describe(node), children=[])

            return dict(
                code=code,
                title=source["title"],
                status=ready["status"],
                detail=ready["detail"],
                evidence_refs=ready["evidence_refs"],
                children=[expand(ready["expression"])]
                if ready["status"] != "satisfied"
                and "unknown" not in ready["expression"]
                else [],
            )

        return dict(
            target=code,
            max_depth=max_depth,
            not_a_schedule=True,
            note="Preparation graph only. No verified offerings, credits, permission, equivalency or semester schedule.",
            tree=visit(code, 0, []),
        )


def main():
    rules = AcademicRules()
    dump(DATA / "rules.json", rules.rules)
    print(
        "Curated",
        len(rules.rules["prerequisites"]),
        "course prerequisite rules and",
        len(rules.rules["requirements"]),
        "selected academic mappings.",
    )


if __name__ == "__main__":
    main()
