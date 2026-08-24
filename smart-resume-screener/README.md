# Smart Resume Screener

Parses resumes, extracts structured skills/experience/education, and uses an
LLM to compute a semantic match score (1–10) between a candidate and a job
description — with justification and a ranked shortlist.

## Architecture

```
frontend/index.html        Single-page dashboard (vanilla HTML/JS/CSS)
        |
        v  (fetch calls)
backend/app/main.py         FastAPI app entrypoint
        |
        +-- routers/
        |     jobs.py        POST/GET job descriptions
        |     resumes.py     POST resume upload -> parse -> store
        |     matches.py     POST run a match, GET shortlist for a job
        |
        +-- services/
        |     parser.py      PDF/text extraction + LLM-based structured field extraction
        |     matcher.py     LLM-based semantic match scoring
        |     llm_client.py  Thin wrapper around the Anthropic API
        |
        +-- models.py         SQLAlchemy ORM models (Resume, JobDescription, MatchResult)
        +-- schemas.py         Pydantic request/response schemas
        +-- database.py        SQLite engine/session setup
```

**Flow:**
1. A job description is posted (`POST /api/jobs/`) and stored.
2. A resume (PDF or .txt) is uploaded (`POST /api/resumes/upload`). Text is
   extracted with `pypdf`, then sent to Claude to extract structured
   `skills` / `experience` / `education` as JSON, which is stored alongside
   the raw text.
3. A match is triggered (`POST /api/matches/`) for a `(resume_id, job_id)`
   pair. The resume text and job text are both sent to Claude, which returns
   a 1–10 score, a short justification, and matched/missing skill lists.
4. The shortlist endpoint (`GET /api/matches/shortlist/{job_id}`) returns all
   scored candidates for a job, ranked by score, optionally filtered by
   `?min_score=`.

**Why an LLM for extraction and scoring, not just regex/keyword matching?**
Resumes and job descriptions are unstructured and inconsistently formatted.
Keyword overlap alone can't recognize that "built REST APIs in FastAPI" is
strong evidence for a job that asks for "Python web framework experience."
An LLM can reason about equivalence and relevance, not just string matches —
that's the "semantic" part of the assignment brief. A lightweight regex
fallback is included in `parser.py` purely so the app degrades gracefully
(not hard-fails) if no API key is configured, e.g. for offline testing of the
non-LLM parts of the pipeline.

## LLM Prompts Used

Both prompts instruct the model to return **only JSON**, so responses can be
parsed directly without additional post-processing (see the "Structured
Outputs" note below for why this matters).

### 1. Structured field extraction (`app/services/parser.py`)

```
You are a resume parser. Read the resume text below and extract structured data.

Return ONLY valid JSON (no markdown fences, no commentary) matching this exact shape:
{
  "candidate_name": "string or null",
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {"company": "string", "title": "string", "duration": "string", "highlights": "string"}
  ],
  "education": [
    {"institution": "string", "degree": "string", "year": "string"}
  ]
}

Rules:
- "skills" should be a flat, deduplicated list of technical + relevant soft skills.
- If a field is unknown, use null or an empty list - never invent information.
- Output must be parseable by json.loads with no post-processing.

Resume text:
---
{resume_text}
---
```

### 2. Match scoring (`app/services/matcher.py`)

This is a direct implementation of the example prompt given in the assignment
brief, extended to also return matched/missing skills for shortlist display:

```
Compare the following resume with this job description and rate fit on 1-10 with justification.

Return ONLY valid JSON (no markdown fences, no commentary) matching this exact shape:
{
  "score": <integer 1-10>,
  "justification": "2-4 sentence explanation of the score",
  "matched_skills": ["skill overlapping between resume and job"],
  "missing_skills": ["required/preferred skill from the job the candidate appears to lack"]
}

Job Description:
---
{job_text}
---

Candidate Resume:
---
{resume_text}
---
```

**Notes on prompt design:**
- Both prompts pin the JSON shape explicitly and forbid markdown fences,
  since models will otherwise wrap output in ` ```json ` blocks that break
  naive `json.loads()` calls. `matcher.py` and `parser.py` still strip fences
  defensively in case the model doesn't comply.
- The score is clamped to `[1, 10]` in code (`matcher.py`) rather than
  trusting the model to always respect the range.
- Resume/job text is truncated before insertion into the prompt to stay
  within reasonable token limits for very long documents.

## Setup & Run

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and set ANTHROPIC_API_KEY

uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000`. Interactive docs (Swagger UI)
are auto-generated by FastAPI at `http://localhost:8000/docs`.

### Frontend

The dashboard is a static file with no build step — just open it in a browser:

```bash
open frontend/index.html      # macOS
# or just double-click frontend/index.html
```

It talks to `http://localhost:8000/api` by default (edit `API_BASE` near the
top of the `<script>` tag in `index.html` if your backend runs elsewhere).

### Try it with the sample data

Sample files are in `backend/sample_data/`:
- `sample_job.txt` — a Backend Engineer job description
- `sample_resume_1.txt` — a strong match
- `sample_resume_2.txt` — a weaker/partial match (frontend-focused candidate)

Paste the job text into the dashboard's "Post a job description" panel,
upload both sample resumes, run a match for each, then load the shortlist to
see them ranked.

## API Reference (quick)

| Method | Path                              | Description                          |
|--------|------------------------------------|---------------------------------------|
| POST   | `/api/jobs/`                       | Create a job description              |
| GET    | `/api/jobs/`                       | List job descriptions                 |
| POST   | `/api/resumes/upload`              | Upload + parse a resume (PDF/.txt)    |
| GET    | `/api/resumes/`                    | List parsed resumes                   |
| POST   | `/api/matches/`                    | Score a resume against a job          |
| GET    | `/api/matches/shortlist/{job_id}`  | Ranked shortlist for a job            |

Full interactive docs: `http://localhost:8000/docs`.

## Design decisions / trade-offs

- **SQLite over Postgres** for zero-setup local running; swapping is a
  one-line change to `DATABASE_URL` since everything goes through SQLAlchemy.
- **LLM used for both extraction and scoring**, per the assignment's LLM
  Usage Guidance. Deterministic, no-LLM logic (score clamping, JSON fence
  stripping, resume text truncation) is layered around the LLM calls to keep
  behavior predictable.
- **Frontend kept framework-free** (vanilla HTML/JS) since the assignment
  marks the dashboard as optional — this keeps the deliverable focused on the
  backend/LLM pipeline that's actually being evaluated.

## Possible next steps

- Batch upload + batch scoring for a whole resume folder against one job
- Auth so multiple recruiters can use isolated workspaces
- Caching identical (resume, job) match requests to avoid duplicate LLM calls
- Swap SQLite for Postgres in a deployed environment
