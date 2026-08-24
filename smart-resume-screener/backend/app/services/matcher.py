"""
Matching service.

Computes a 1-10 fit score (with justification) between a candidate resume
and a job description, using the LLM for semantic matching rather than
naive keyword overlap - this is the "Semantic matching & scoring" piece
called out in the assignment's LLM Usage Guidance.
"""

import json
import re
from typing import Dict, Any

from app.services.llm_client import call_claude

MATCH_PROMPT = """Compare the following resume with this job description and rate fit on 1-10 with justification.

Return ONLY valid JSON (no markdown fences, no commentary) matching this exact shape:
{{
  "score": <integer 1-10>,
  "justification": "2-4 sentence explanation of the score",
  "matched_skills": ["skill overlapping between resume and job"],
  "missing_skills": ["required/preferred skill from the job the candidate appears to lack"]
}}

Job Description:
---
{job_text}
---

Candidate Resume:
---
{resume_text}
---
"""


def score_resume_against_job(resume_text: str, job_text: str) -> Dict[str, Any]:
    prompt = MATCH_PROMPT.format(job_text=job_text[:8000], resume_text=resume_text[:8000])

    raw_response = call_claude(prompt, max_tokens=800)
    cleaned = _strip_code_fences(raw_response)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # If the model wraps JSON in prose despite instructions, try to salvage it.
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise ValueError(f"Could not parse LLM match response: {raw_response!r}")
        data = json.loads(match.group(0))

    score = int(data.get("score", 0))
    score = max(1, min(10, score))  # clamp to valid range

    return {
        "score": score,
        "justification": data.get("justification", "").strip(),
        "matched_skills": data.get("matched_skills", []) or [],
        "missing_skills": data.get("missing_skills", []) or [],
    }


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(json)?", "", text).rstrip("`").strip()
    return text
