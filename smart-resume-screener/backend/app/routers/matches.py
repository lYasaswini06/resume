from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.services.matcher import score_resume_against_job

router = APIRouter()


@router.post("/", response_model=schemas.MatchOut)
def create_match(request: schemas.MatchRequest, db: Session = Depends(get_db)):
    resume = db.query(models.Resume).filter(models.Resume.id == request.resume_id).first()
    job = db.query(models.JobDescription).filter(models.JobDescription.id == request.job_id).first()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    result = score_resume_against_job(resume.raw_text, job.raw_text)

    db_match = models.MatchResult(
        resume_id=resume.id,
        job_id=job.id,
        score=result["score"],
        justification=result["justification"],
        matched_skills=result["matched_skills"],
        missing_skills=result["missing_skills"],
    )
    db.add(db_match)
    db.commit()
    db.refresh(db_match)
    return db_match


@router.get("/shortlist/{job_id}", response_model=List[schemas.ShortlistEntry])
def get_shortlist(job_id: int, min_score: int = 1, db: Session = Depends(get_db)):
    """
    Return all scored candidates for a job, ranked highest score first.
    Optionally filter with ?min_score=7 to only show strong matches.
    """
    job = db.query(models.JobDescription).filter(models.JobDescription.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    matches = (
        db.query(models.MatchResult)
        .filter(models.MatchResult.job_id == job_id, models.MatchResult.score >= min_score)
        .order_by(models.MatchResult.score.desc())
        .all()
    )

    shortlist = []
    for m in matches:
        shortlist.append(
            schemas.ShortlistEntry(
                resume_id=m.resume.id,
                candidate_name=m.resume.candidate_name,
                filename=m.resume.filename,
                score=m.score,
                justification=m.justification,
                matched_skills=m.matched_skills,
                missing_skills=m.missing_skills,
            )
        )
    return shortlist
