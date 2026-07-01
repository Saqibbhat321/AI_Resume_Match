"""FastAPI application wiring the services into HTTP endpoints."""

from __future__ import annotations

import logging
import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, status
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Base, engine, get_db
from app.models import Job
from app.schemas import (
    JobOut,
    MatchRequest,
    MatchResponse,
    ParseResponse,
    SearchRequest,
    SearchResponse,
    SearchResult,
    SkillsRequest,
    SkillsResponse,
)
from app.services.llm import SuggestionService
from app.services.matcher import Matcher
from app.services.parser import ResumeParser
from app.services.search import SearchService
from app.services.skills import SkillExtractor

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("ai_resume_match")

# Single shared search index for the process. It is loaded once at startup if a
# persisted index exists; otherwise endpoints that need it return 503.
search_service = SearchService()
suggestion_service = SuggestionService()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create tables and load the FAISS index (if present) at startup."""
    Base.metadata.create_all(bind=engine)
    try:
        search_service.load()
        logger.info("FAISS index loaded.")
    except FileNotFoundError:
        logger.warning("No FAISS index found. Run `python -m scripts.seed` to enable search.")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    description=(
        "AI-powered job search and resume matching.\n\n"
        "- **Semantic search** over jobs using embeddings + FAISS (cosine similarity).\n"
        "- **Resume parsing** (PDF/DOCX/TXT) and **skill extraction**.\n"
        "- **Match report**: skill gap, match score, and LLM suggestions (with fallback).\n\n"
        "Try the endpoints below, or use the demo UI at **/ui**."
    ),
    openapi_tags=[
        {"name": "Health", "description": "Service and LLM health checks."},
        {"name": "Jobs", "description": "Browse stored jobs."},
        {"name": "Resume", "description": "Parse resumes and extract skills."},
        {"name": "Search", "description": "Semantic job search."},
        {"name": "Match", "description": "Resume-to-job match report with AI suggestions."},
    ],
)

# Serve the minimal demo UI at /ui (static single-page app).
_STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/ui", StaticFiles(directory=_STATIC_DIR, html=True), name="ui")


def get_search_service() -> SearchService:
    """Dependency that guarantees a ready search index or returns 503."""
    if not search_service.is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Search index not available. Run `python -m scripts.seed` first.",
        )
    return search_service


def _job_to_out(job: Job) -> JobOut:
    return JobOut(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        skills=job.skills_list(),
    )


@app.get("/")
def root() -> dict[str, str]:
    return {"message": f"{settings.app_name} is running.", "docs": "/docs", "ui": "/ui"}


@app.get("/health", tags=["Health"], summary="Liveness check")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/health/llm", tags=["Health"], summary="Check if the LLM key works")
def health_llm() -> dict[str, object]:
    """Check whether the configured LLM key actually works.

    Makes one tiny live call. ``source == "llm"`` means the provider (e.g. Grok)
    responded; ``"rule-based"`` means no key, a bad key, or an API error (the
    app then falls back automatically).
    """
    _, source = suggestion_service.generate(
        resume_text="Python developer.",
        job_title="Software Engineer",
        missing_skills=["docker"],
    )
    return {
        "key_configured": bool(settings.openai_api_key.strip()),
        "base_url": settings.openai_base_url or "https://api.openai.com/v1",
        "model": settings.openai_model,
        "source": source,
        "working": source == "llm",
    }


@app.get("/jobs", response_model=list[JobOut], tags=["Jobs"], summary="List all jobs")
def list_jobs(db: Session = Depends(get_db)) -> list[JobOut]:
    """Return all stored jobs."""
    jobs = db.execute(select(Job).order_by(Job.id)).scalars().all()
    return [_job_to_out(job) for job in jobs]


@app.post(
    "/resume/skills",
    response_model=SkillsResponse,
    tags=["Resume"],
    summary="Extract skills from resume text",
)
def extract_skills(payload: SkillsRequest) -> SkillsResponse:
    """Extract skills from raw resume text."""
    return SkillsResponse(skills=SkillExtractor.extract(payload.text))


async def _parse_uploaded_resume(file: UploadFile) -> str:
    """Validate, persist to a temp file, and parse an uploaded resume to text."""
    extension = os.path.splitext(file.filename or "")[1].lower()
    if extension not in ResumeParser.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Use: {', '.join(ResumeParser.SUPPORTED_EXTENSIONS)}.",
        )

    with tempfile.NamedTemporaryFile(delete=False, suffix=extension) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        return ResumeParser.parse(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post(
    "/resume/skills/upload",
    response_model=SkillsResponse,
    tags=["Resume"],
    summary="Extract skills from an uploaded resume file",
)
async def extract_skills_from_file(file: UploadFile = File(...)) -> SkillsResponse:
    """Extract skills from an uploaded PDF/DOCX/TXT resume."""
    text = await _parse_uploaded_resume(file)
    return SkillsResponse(skills=SkillExtractor.extract(text))


@app.post(
    "/resume/parse",
    response_model=ParseResponse,
    tags=["Resume"],
    summary="Parse a resume file into text + skills",
)
async def parse_resume(file: UploadFile = File(...)) -> ParseResponse:
    """Parse an uploaded resume into plain text plus extracted skills.

    Used by the demo UI so an uploaded file can drive search and matching.
    """
    text = await _parse_uploaded_resume(file)
    return ParseResponse(text=text, skills=SkillExtractor.extract(text))


@app.post(
    "/search",
    response_model=SearchResponse,
    tags=["Search"],
    summary="Semantic job search",
)
def semantic_search(
    payload: SearchRequest,
    db: Session = Depends(get_db),
    service: SearchService = Depends(get_search_service),
) -> SearchResponse:
    """Find the jobs most semantically similar to the query.

    Results below ``min_score`` (cosine similarity) are dropped, so an
    irrelevant query can legitimately return an empty list.
    """
    hits = service.search(payload.query, top_k=payload.top_k)

    results: list[SearchResult] = []
    for job_id, score in hits:
        if score < payload.min_score:
            continue
        job = db.get(Job, job_id)
        if job is not None:
            results.append(SearchResult(job=_job_to_out(job), score=score))

    return SearchResponse(query=payload.query, results=results)


@app.post(
    "/match",
    response_model=MatchResponse,
    tags=["Match"],
    summary="Resume-to-job match report",
)
def match_resume(
    payload: MatchRequest,
    db: Session = Depends(get_db),
) -> MatchResponse:
    """Produce a match report and improvement suggestions for one job."""
    job = db.get(Job, payload.job_id)
    if job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {payload.job_id} not found.",
        )

    report = Matcher.analyze(payload.resume_text, job.skills_list())
    suggestions, source = suggestion_service.generate(
        resume_text=payload.resume_text,
        job_title=job.title,
        missing_skills=report.missing_skills,
    )

    return MatchResponse(
        job=_job_to_out(job),
        match_score=report.match_score,
        matched_skills=report.matched_skills,
        missing_skills=report.missing_skills,
        suggestions=suggestions,
        suggestions_source=source,
    )
