"""
Pydantic schemas — request/response shapes for the API.
Kept separate from the ORM models (app/models.py) so the API contract
can evolve independently of the DB schema.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class JobCreate(BaseModel):
    title: str
    raw_text: str


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    raw_text: str
    created_at: datetime


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    candidate_name: Optional[str]
    filename: str
    skills: Optional[List[str]] = None
    experience: Optional[List[Dict[str, Any]]] = None
    education: Optional[List[Dict[str, Any]]] = None
    created_at: datetime


class MatchRequest(BaseModel):
    resume_id: int
    job_id: int


class MatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resume_id: int
    job_id: int
    score: int
    justification: str
    matched_skills: Optional[List[str]] = None
    missing_skills: Optional[List[str]] = None
    created_at: datetime


class ShortlistEntry(BaseModel):
    resume_id: int
    candidate_name: Optional[str]
    filename: str
    score: int
    justification: str
    matched_skills: Optional[List[str]] = None
    missing_skills: Optional[List[str]] = None
