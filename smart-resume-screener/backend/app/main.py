"""
Smart Resume Screener - FastAPI entrypoint

This app exposes a small REST API that:
  1. Accepts resume file uploads (PDF or plain text) + a job description
  2. Extracts structured data from the resume (skills, experience, education)
  3. Uses an LLM (Claude) to compute a 1-10 match score with justification
  4. Persists parsed resumes + scores to a local SQLite database
  5. Serves a "shortlist" endpoint that ranks candidates for a given job

Run locally with:
    uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import resumes, jobs, matches

app = FastAPI(
    title="Smart Resume Screener",
    description="Parses resumes, extracts skills, and matches candidates to job descriptions using an LLM.",
    version="1.0.0",
)

# Allow the local dashboard (or any frontend) to call this API during development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def health_check():
    return {"status": "ok", "service": "smart-resume-screener"}


app.include_router(jobs.router, prefix="/api/jobs", tags=["jobs"])
app.include_router(resumes.router, prefix="/api/resumes", tags=["resumes"])
app.include_router(matches.router, prefix="/api/matches", tags=["matches"])
