"""
Resume parsing service.

Two responsibilities:
  1. `extract_text()`   - pull raw text out of an uploaded PDF or .txt file
  2. `extract_structured_fields()` - turn that raw text into skills / experience /
     education using the LLM. We deliberately use the LLM for this step (rather
     than pure regex) because resumes are wildly inconsistent in formatting -
     an LLM generalizes far better than hand-rolled rules, at the cost of a
     small amount of latency/cost per resume.

A lightweight regex-based fallback is included so the app still works (in a
degraded way) if no ANTHROPIC_API_KEY is configured, e.g. for local dev.
"""

import io
import json
import re
from typing import Dict, Any

from pypdf import PdfReader

from app.services.llm_client import call_claude


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extract raw text from an uploaded resume file (PDF or .txt)."""
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()
    # Fallback: treat as plain text (utf-8, ignoring undecodable bytes)
    return file_bytes.decode("utf-8", errors="ignore").strip()


STRUCTURE_PROMPT = """You are a resume parser. Read the resume text below and extract structured data.

Return ONLY valid JSON (no markdown fences, no commentary) matching this exact shape:
{{
  "candidate_name": "string or null",
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {{"company": "string", "title": "string", "duration": "string", "highlights": "string"}}
  ],
  "education": [
    {{"institution": "string", "degree": "string", "year": "string"}}
  ]
}}

Rules:
- "skills" should be a flat, deduplicated list of technical + relevant soft skills.
- If a field is unknown, use null or an empty list - never invent information.
- Output must be parseable by json.loads with no post-processing.

Resume text:
---
{resume_text}
---
"""


def extract_structured_fields(resume_text: str) -> Dict[str, Any]:
    """
    Use the LLM to convert raw resume text into structured fields.
    Falls back to a simple heuristic parser if the LLM call fails
    (e.g. missing API key in a local/offline dev environment).
    """
    prompt = STRUCTURE_PROMPT.format(resume_text=resume_text[:12000])  # guard token limits

    try:
        raw_response = call_claude(prompt, max_tokens=1500)
        cleaned = _strip_code_fences(raw_response)
        data = json.loads(cleaned)
        return {
            "candidate_name": data.get("candidate_name"),
            "skills": data.get("skills", []) or [],
            "experience": data.get("experience", []) or [],
            "education": data.get("education", []) or [],
        }
    except Exception:
        return _heuristic_fallback(resume_text)


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(json)?", "", text).rstrip("`").strip()
    return text


def _heuristic_fallback(resume_text: str) -> Dict[str, Any]:
    """
    Very rough regex-based fallback so the pipeline degrades gracefully
    instead of hard-failing when the LLM is unavailable. Not a substitute
    for the LLM-based extraction - just keeps the demo runnable offline.
    """
    common_skills = [
        "python", "java", "javascript", "typescript", "node.js", "react",
        "fastapi", "django", "flask", "sql", "postgresql", "mysql", "mongodb",
        "docker", "kubernetes", "aws", "gcp", "azure", "git", "ci/cd",
        "machine learning", "nlp", "llm", "rest api", "graphql",
    ]
    text_lower = resume_text.lower()
    found_skills = [s for s in common_skills if s in text_lower]

    name_match = re.search(r"^([A-Z][a-z]+\s[A-Z][a-z]+)", resume_text.strip())
    candidate_name = name_match.group(1) if name_match else None

    return {
        "candidate_name": candidate_name,
        "skills": found_skills,
        "experience": [],
        "education": [],
    }
