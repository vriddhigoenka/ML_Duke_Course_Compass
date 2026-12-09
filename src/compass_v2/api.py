"""Typed local FastAPI service. AI-generated. No public publication or accounts."""

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from . import ROOT, DATA, VERSION
from .schemas import (
    GoalProfile,
    CompareRequest,
    PathwayRequest,
    Feedback,
    RecommendationResponse,
    TAXONOMY,
)
from .service import Compass
from .ingestion import legacy_check
from .retrieval import SKILLS
from . import review


class RequestLimits:
    """Bound actual streamed body size before parsing; reject cross-origin writes."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers", []))
        method = scope["method"]
        path = scope["path"]
        if method in ["POST", "PUT", "PATCH"]:
            origin = headers.get(b"origin", b"").decode()
            host = headers.get(b"host", b"").decode()
            allowed = {"http://" + host}
            if os.getenv("APP_ORIGIN"):
                allowed.add(os.environ["APP_ORIGIN"].rstrip("/"))
            if origin and origin not in allowed:
                return await JSONResponse({"detail": "Origin rejected"}, 403)(
                    scope, receive, send
                )
            limit = 2_000_000 if path.endswith("/review/import") else 64_000
            body = b""
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                body += message.get("body", b"")
                if len(body) > limit:
                    return await JSONResponse(
                        {"detail": "Request body too large"}, 413
                    )(scope, receive, send)
                if not message.get("more_body"):
                    break
            sent = False

            async def replay():
                nonlocal sent
                if not sent:
                    sent = True
                    return {"type": "http.request", "body": body, "more_body": False}
                return await receive()

            return await self.app(scope, replay, send)
        return await self.app(scope, receive, send)


def create_app(semantic=True):
    legacy_check()
    engine = Compass(semantic)
    app = FastAPI(
        title="Duke Course Compass goal-first API",
        version="2.0",
        docs_url="/api/v2/docs",
        openapi_url="/api/v2/openapi.json",
    )
    app.state.engine = engine
    app.state.local_review = True
    gate = threading.BoundedSemaphore(1)
    app.add_middleware(RequestLimits)

    @app.middleware("http")
    async def browser_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path in ["/", "/app.js", "/style.css", "/review"]:
            response.headers["Cache-Control"] = "no-cache"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'"
            )
        return response

    @app.exception_handler(ValueError)
    async def value_error(request, error):
        return JSONResponse({"detail": str(error)[:300]}, 400)

    @app.get("/health")
    def health():
        return dict(
            status="ok",
            version=VERSION,
            corpus=engine.index.report["corpus_sha256"],
            semantic=engine.index.model is not None,
            trained_new_ranker=engine.active is not None
            and getattr(engine.active, "trained", True),
        )

    @app.get("/api/v2/taxonomy")
    def taxonomy():
        return TAXONOMY

    @app.get("/api/v2/catalog")
    def catalog():
        return dict(
            courses=engine.index.courses,
            versions=engine.versions(),
            report=engine.index.report,
        )

    @app.get("/api/v2/model-info")
    def models():
        info = engine.index.model_info()
        if engine.active is not None:
            info.update(
                mode=(
                    "Reviewed-data ranker"
                    if getattr(engine.active, "trained", True)
                    else "Reviewed retrieval baseline"
                )
                + " over the versioned catalog",
                skill_model_available=hasattr(engine.active, "skill_meta"),
                new_evaluation="Active bundle has a sealed final ranking evaluation; see its versioned report.",
                context_weights={
                    "status": (
                        "Context features are scored by the selected ranker; no fixed context bonus."
                        if getattr(engine.active, "trained", True)
                        else "Fixed career/industry settings chosen on validation; no learned scorer."
                    )
                },
            )
        return {
            **info,
            "trained_ranker_available": engine.active is not None
            and getattr(engine.active, "trained", True),
            "reviewed_selection_available": engine.active is not None,
            "active_model_error": engine.active_error,
            "active_model_id": engine.active.metadata["id"] if engine.active else None,
        }

    @app.get("/api/v2/skills")
    def skills():
        return SKILLS

    @app.post("/api/v2/profile/validate")
    def validate_profile(profile: GoalProfile):
        return profile.model_dump()

    @app.get("/api/v2/coverage")
    def coverage():
        return dict(
            report=engine.index.report,
            sources=[
                {k: v for k, v in s.items() if k not in ["path"]}
                for s in json.loads((DATA / "registry.json").read_text())
            ],
            rule_count=len(engine.rules.rules["requirements"]),
            notes=[
                "No complete degree audit",
                "New model evaluation locked until reviewed labels",
            ],
        )

    @app.get("/api/v2/course/{id}")
    def course(id: str):
        if id not in engine.index.byid:
            raise HTTPException(404, "Unknown course")
        return engine.index.byid[id]

    @app.post("/api/v2/recommend", response_model=RecommendationResponse)
    def recommend(profile: GoalProfile):
        if not gate.acquire(blocking=False):
            raise HTTPException(429, "Model busy; retry shortly")
        try:
            return engine.recommend(profile)
        finally:
            gate.release()

    @app.post("/api/v2/compare")
    def compare(request: CompareRequest):
        return engine.compare(request, request.course_ids)

    @app.post("/api/v2/pathway")
    def pathway(request: PathwayRequest):
        return engine.rules.pathway(
            request.course_code,
            [x.model_dump() for x in request.completed_courses],
            request.max_depth,
        )

    @app.post("/api/v2/feedback")
    def feedback(request: Feedback):
        if request.corpus_sha256 != engine.index.report["corpus_sha256"]:
            raise HTTPException(409, "Stale corpus version")
        if request.course_id not in request.displayed_course_ids or any(
            id not in engine.index.byid for id in request.displayed_course_ids
        ):
            raise HTTPException(400, "Feedback must identify a displayed course")
        db = sqlite3.connect(DATA / "runtime.sqlite3")
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS feedback (timestamp TEXT,payload TEXT)"
            )
            db.execute(
                "INSERT INTO feedback VALUES (?,?)",
                (datetime.now(timezone.utc).isoformat(), request.model_dump_json()),
            )
        db.close()
        return dict(status="recorded-for-future-review", online_learning=False)

    @app.get("/api/v2/experiments")
    def experiments():
        p = DATA / "benchmark/manifest.json"
        return dict(
            new_benchmark=json.loads(p.read_text())
            if p.exists()
            else {"status": "Not prepared"},
            historical_scores_not_comparable=True,
            new_final_test=(
                "Active model has a sealed final ranking evaluation."
                if engine.active is not None
                else "Locked pending independent review and frozen model selection"
            ),
            available_models=models(),
        )

    @app.get("/api/v2/review/packet")
    def review_packet(task: str = "relevance", split: str = "train"):
        if not app.state.local_review:
            raise HTTPException(403, "Annotation workspace is local-only")
        return review.packet(task, split)

    @app.get("/api/v2/review/status")
    def review_status():
        return review.status()

    @app.post("/api/v2/review/import")
    def review_import(submission: dict):
        if not app.state.local_review:
            raise HTTPException(403, "Annotation import is local-only")
        return review.import_review(submission)

    @app.get("/review")
    def review_page():
        if not app.state.local_review:
            raise HTTPException(403, "Annotation workspace is local-only")
        return FileResponse(Path(__file__).parent / "web/review.html")

    @app.get("/review.js")
    def review_js():
        return FileResponse(
            Path(__file__).parent / "web/review.js", media_type="text/javascript"
        )

    @app.get("/")
    def index():
        return FileResponse(Path(__file__).parent / "web/index.html")

    @app.get("/app.js")
    def js():
        return FileResponse(
            Path(__file__).parent / "web/app.js", media_type="text/javascript"
        )

    @app.get("/style.css")
    def css():
        return FileResponse(
            Path(__file__).parent / "web/style.css", media_type="text/css"
        )

    @app.get("/assets/duke-university-logo.webp")
    def logo():
        return FileResponse(
            ROOT / "src/web/assets/duke-university-logo.webp", media_type="image/webp"
        )

    return app
