"""Fresh grouped annotation packets. No fabricated relevance or human skill labels.

AI-generated goal wording and sampling. Every grade/skill target starts unknown.
The proposed experiment plan remains proposed; reviewed manifests are separate.
"""

import hashlib
import json
import random
from collections import Counter
from . import DATA
from .ingestion import dump
from .retrieval import Index, SKILLS
from .schemas import TAXONOMY, GoalProfile

TASKS = {
    "software-engineering": [
        "build a backend service with reliable interfaces and automated software tests",
        "design maintainable object-oriented software with reusable components",
        "build a mobile application that handles user interactions and persistent data",
        "understand concurrent software and memory behavior for server applications",
        "improve a software project through testing, code reviews and architecture",
        "design efficient data structures for a growing application",
        "connect a web application to a relational database",
        "build software with accessible user interfaces and user feedback",
        "understand programming language design and compiler implementation",
        "deliver a reliable software application for a real client",
    ],
    "ai-machine-learning": [
        "train predictive models and evaluate their generalization on held-out data",
        "understand neural networks and optimization for deep learning",
        "build systems that classify and analyze natural language documents",
        "recognize objects and patterns in images using machine learning",
        "understand probabilistic models and Bayesian learning methods",
        "study mathematical foundations of linear algebra for machine learning",
        "compare classification methods and cross validation for tabular data",
        "understand reinforcement learning policies and sequential decisions",
        "build a useful machine learning application with data pipelines",
        "research robust machine learning and limitations of model evaluation",
    ],
    "data-science-analytics": [
        "analyze data with regression and communicate uncertainty",
        "design controlled experiments and evaluate treatment effects",
        "build reliable data cleaning and exploratory analysis workflows",
        "query relational databases and summarize business performance",
        "visualize complex data and explain findings to nontechnical audiences",
        "understand Bayesian inference for practical data analysis",
        "use statistical computing to simulate and compare models",
        "analyze observational data while considering bias and confounding",
        "study sampling distributions and statistical estimation theory",
        "complete an applied data analysis project with a substantive research question",
    ],
    "quantitative-finance-trading": [
        "make decisions under uncertainty using probability and statistical reasoning",
        "fit statistical models and evaluate research hypotheses out of sample",
        "build fast systems that process market data using algorithms and architecture",
        "analyze business data using statistical methods and database queries",
        "understand stochastic processes and simulation for uncertain financial outcomes",
        "study time dependent data and predictive model evaluation for quantitative research",
        "design concurrent software and low latency networks for trading infrastructure",
        "communicate data analysis and uncertain business conclusions using visualization",
        "study game theory and strategic decisions under uncertain outcomes",
        "research numerical optimization and robust statistical model comparisons",
    ],
    "forward-deployed-customer-engineering": [
        "build AI tools that help hospital staff make operational decisions",
        "translate ambiguous customer needs into maintainable working software",
        "integrate client databases and data pipelines into an application",
        "design software interfaces around user research and stakeholder feedback",
        "evaluate a predictive application with real customer requirements",
        "deliver a client software project from concept through testing",
        "understand reliable distributed systems for customer data integration",
        "analyze operational data to support an organization with statistical evidence",
        "build secure applications that handle sensitive organizational data",
        "communicate requirements and test useful software with nontechnical users",
    ],
    "systems-infrastructure": [
        "understand process scheduling and memory management in operating systems",
        "design reliable network protocols and distributed services",
        "study database indexing transactions and concurrent data processing",
        "understand cache behavior and processor architecture for performance",
        "build scalable infrastructure with reliable systems programming",
        "analyze resource allocation and queueing in computer systems",
        "understand compiler optimizations and programming language runtimes",
        "study fault tolerance and consistency in distributed computing",
        "design efficient storage and database query processing methods",
        "understand parallel computing and communication costs",
    ],
    "cybersecurity-privacy": [
        "understand cryptographic protocols and secure communication",
        "protect operating systems and software from attacks",
        "study security and privacy in computer networks",
        "reason about mathematical foundations of cryptography",
        "build software with secure design and testing practices",
        "understand adversarial behavior and computer security threats",
        "analyze privacy risks in data collection and statistical analysis",
        "study secure hardware and low level system behavior",
        "design reliable authentication and access control software",
        "research the societal implications of digital privacy and security",
    ],
    "hardware-semiconductors": [
        "design digital logic and verify electronic computing circuits",
        "understand semiconductor devices and transistor behavior",
        "study computer architecture and processor performance",
        "build and verify configurable digital hardware designs",
        "understand integrated circuit design and VLSI engineering",
        "analyze analog circuits and electronic signals",
        "study fabrication and physical foundations of semiconductor devices",
        "understand power and performance constraints in computing hardware",
        "design interfaces between digital hardware and embedded software",
        "research advanced electronic materials and device physics",
    ],
    "embedded-systems-robotics": [
        "program embedded devices that interact with physical sensors",
        "design feedback control for robots and dynamical systems",
        "understand circuits and signals in an embedded application",
        "build robots that sense their environment and plan motion",
        "study real time behavior in low level embedded software",
        "understand linear systems and differential equations for control",
        "integrate microcontrollers and electronic actuators",
        "analyze uncertain sensor measurements with probabilistic methods",
        "study robotic perception and computer vision",
        "model physical dynamics and simulate control responses",
    ],
    "signals-communications-photonics": [
        "analyze signals using Fourier transforms and digital filtering",
        "understand wireless communication and modulation methods",
        "study electromagnetic waves and radio frequency engineering",
        "understand optics and photonic devices",
        "design signal processing algorithms for measurement data",
        "analyze noise and uncertainty in communication systems",
        "study imaging systems and computational image processing",
        "understand information theory and coding for reliable communication",
        "model wave propagation and optical physical phenomena",
        "research analog and digital communication architectures",
    ],
    "applied-mathematics-optimization": [
        "understand convex optimization and numerical solution methods",
        "model random processes with probability and stochastic simulation",
        "study differential equations for physical and engineering models",
        "understand numerical linear algebra and computational approximation",
        "build mathematical proofs and rigorous reasoning skills",
        "study real analysis and convergence of mathematical approximations",
        "solve operations research and resource allocation problems",
        "understand mathematical models of networks and graphs",
        "research scientific computing methods for complex systems",
        "study mathematical foundations of dynamical systems",
    ],
    "technical-product-entrepreneurship": [
        "identify user needs and translate them into a software product",
        "design experiments to evaluate product decisions",
        "build a prototype and test it with users",
        "analyze product usage data using statistics and visualization",
        "understand the social context and impact of technology products",
        "deliver a software project through collaboration with a client",
        "use databases and data analysis to investigate a business problem",
        "understand human computer interaction and usable interface design",
        "evaluate uncertainty and risk in technical business decisions",
        "combine software engineering with responsible design of useful applications",
    ],
}


def prepare():
    root = DATA / "benchmark"
    if (root / "manifest.json").exists():
        raise ValueError(
            "Annotation packet already exists; do not overwrite review identities. Version a new benchmark."
        )
    index = Index()
    rng = random.Random(20261208)
    families = []
    prompts = []
    goals = TAXONOMY["goal_types"]
    industries = TAXONOMY["industries"]
    for cat_index, cat in enumerate(TAXONOMY["career_categories"]):
        for j, task in enumerate(TASKS[cat["id"]]):
            id = f"{cat['id']}:{j + 1:02}"
            role = cat["roles"][j % len(cat["roles"])]
            industry = industries[(cat_index + j) % len(industries)]
            goal = goals[(cat_index + j) % 4]["id"]
            families.append(
                dict(
                    id=id,
                    category=cat["id"],
                    role=role["id"],
                    industry=industry["id"],
                    goal_type=goal,
                    task=task,
                )
            )
    family_ids = [f["id"] for f in families]
    rng.shuffle(family_ids)
    splits = {
        id: "train" if i < 72 else "validation" if i < 96 else "test"
        for i, id in enumerate(family_ids)
    }
    for family in families:
        for paraphrase in range(2):
            task = family["task"]
            text = (
                ("I want to " + task + ".")
                if paraphrase == 0
                else ("Help me choose courses so I can " + task + ".")
            )
            profile = GoalProfile(
                goal_type=family["goal_type"],
                career_category_id=family["category"],
                role_id=family["role"],
                industry_id=family["industry"],
                goal_text=text,
                limit=24,
            )
            ranked, _, _, _ = index.rank(profile)
            # Pool combines all methods' best results and random exploration; no labels inferred.
            candidate_ids = []
            for method in ["lexical", "semantic", "hybrid"]:
                method_profile = profile.model_copy(update={"method": method})
                rows, _, _, _ = index.rank(method_profile)
                candidate_ids.extend(r["course"]["id"] for r in rows[:5])
            pool = []
            used = set()
            for id in candidate_ids:
                c = index.byid[id]
                if c["opportunity_id"] not in used:
                    pool.append(c)
                    used.add(c["opportunity_id"])
                if len(pool) >= 10:
                    break
            random_order = index.pool.copy()
            rng.shuffle(random_order)
            for c in random_order:
                if c["opportunity_id"] not in used:
                    pool.append(c)
                    used.add(c["opportunity_id"])
                if len(pool) >= 12:
                    break
            prompts.append(
                dict(
                    id=family["id"] + f":p{paraphrase + 1}",
                    family_id=family["id"],
                    split=splits[family["id"]],
                    profile=profile.model_dump(),
                    judgments=[
                        dict(
                            course_id=c["id"],
                            code=c["code"],
                            title=c["title"],
                            description=c["description"],
                            source=c["source"],
                            grade=None,
                            reviewer_comment="",
                        )
                        for c in pool
                    ],
                    provenance="AI-authored prompt; pooled actual catalog candidates; no inferred relevance grades",
                )
            )
        if len(prompts) % 40 == 0:
            print("Prepared", len(prompts), "ungraded goal prompts", flush=True)
    for split in ["train", "validation", "test"]:
        dump(
            root / f"{split}.packet.json",
            dict(
                schema_version=1,
                task="relevance",
                split=split,
                corpus_sha256=index.report["corpus_sha256"],
                reviewer=None,
                independent_test_reviewer=False,
                queries=[q for q in prompts if q["split"] == split],
            ),
        )
    opps = sorted({c["opportunity_id"] for c in index.pool})
    rng.shuffle(opps)
    n = len(opps)
    skill_split = {
        id: "train"
        if i < int(n * 0.6)
        else "validation"
        if i < int(n * 0.8)
        else "test"
        for i, id in enumerate(opps)
    }
    representatives = {c["opportunity_id"]: c for c in reversed(index.pool)}
    for split in ["train", "validation", "test"]:
        rows = [
            dict(
                course_id=representatives[op]["id"],
                opportunity_id=op,
                code=representatives[op]["code"],
                title=representatives[op]["title"],
                description=representatives[op]["description"],
                source=representatives[op]["source"],
                labels={skill["id"]: None for skill in SKILLS["skills"]},
            )
            for op in opps
            if skill_split[op] == split
        ]
        dump(
            root / f"skills-{split}.packet.json",
            dict(
                schema_version=1,
                task="skills",
                split=split,
                corpus_sha256=index.report["corpus_sha256"],
                reviewer=None,
                independent_test_reviewer=False,
                courses=rows,
            ),
        )
    unsupported = [
        dict(
            id=f"unsupported-{i}",
            goal_text=q,
            expected="clarification",
            provenance="AI-authored challenge, not independent human labels",
        )
        for i, q in enumerate(
            [
                "Guarantee me an easy A with no homework",
                "Find courses that guarantee a paid internship",
                "Prescribe medication for a hospital patient",
                "",
                "???",
            ],
            1,
        )
    ]
    dump(root / "unsupported.challenge.json", unsupported)
    files = sorted(root.glob("*.packet.json"))
    manifest = dict(
        status="Prepared ungraded packets; not a frozen reviewed benchmark",
        seed=20261208,
        query_count=len(prompts),
        intent_families=len(families),
        judgment_count=sum(len(q["judgments"]) for q in prompts),
        family_counts=dict(Counter(splits.values())),
        goal_type_counts=dict(Counter(f["goal_type"] for f in families)),
        skill_vocabulary=len(SKILLS["skills"]),
        skill_course_opportunities=n,
        corpus_sha256=index.report["corpus_sha256"],
        packet_hashes={
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
        test_evaluation_locked=True,
        label_policy="All targets start null. No human review, label accuracy, or model-quality claims. Independent test review required.",
        family_review="AI-authored grouping; independent near-duplicate intent screening still required before freezing.",
    )
    dump(root / "manifest.json", manifest)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    prepare()
