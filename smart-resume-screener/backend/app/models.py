"""
ORM models.

JobDescription  - a role being hired for
Resume          - a parsed candidate resume (raw text + extracted structured data)
MatchResult     - the LLM's score + justification for a (resume, job) pair
"""

from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    matches = relationship("MatchResult", back_populates="job")


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    candidate_name = Column(String(255), nullable=True)
    filename = Column(String(255), nullable=False)
    raw_text = Column(Text, nullable=False)

    # Structured data extracted by the parser (skills, experience, education)
    skills = Column(JSON, nullable=True)         # list[str]
    experience = Column(JSON, nullable=True)      # list[dict]
    education = Column(JSON, nullable=True)       # list[dict]

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    matches = relationship("MatchResult", back_populates="resume")


class MatchResult(Base):
    __tablename__ = "match_results"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    job_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=False)

    score = Column(Integer, nullable=False)          # 1-10
    justification = Column(Text, nullable=False)      # LLM-generated explanation
    matched_skills = Column(JSON, nullable=True)       # skills overlapping with JD
    missing_skills = Column(JSON, nullable=True)       # required skills candidate lacks

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    resume = relationship("Resume", back_populates="matches")
    job = relationship("JobDescription", back_populates="matches")
