"""
routers/resume.py

Resume coach API endpoints.
All routes require a valid Supabase JWT (enforced by get_current_user dependency).
"""

import os
import io
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..dependencies import get_current_user, get_supabase
from ..services.resume_scorer import ResumeScorer, ResumeScoringResult
from ..services.pdf_parser import extract_text_from_pdf
from ..services.rate_limiter import check_rate_limit

router = APIRouter(prefix="/resume", tags=["resume"])
scorer = ResumeScorer(api_key=os.environ["ANTHROPIC_API_KEY"])


# ── Request / response models ──────────────────────────────────────────────────

class ScoreRequest(BaseModel):
    industry: str = "cybersecurity"


class ScoreResponse(BaseModel):
    resume_id: str
    score: dict
    gaps: list
    top_keywords_missing: list[str]
    top_keywords_present: list[str]
    interview_questions: list[str]
    summary: str
    scored_at: str


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db=Depends(get_supabase),
):
    """
    Upload a resume PDF. Stores it in private Supabase Storage,
    parses the text, and creates a resume record.
    """
    if file.content_type != "application/pdf":
        raise HTTPException(400, "Only PDF files are accepted.")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:  # 5MB limit
        raise HTTPException(400, "File too large. Max size is 5MB.")

    # Store in private bucket — path is user-scoped so no cross-user access
    storage_path = f"{user.id}/resume_{datetime.utcnow().timestamp():.0f}.pdf"
    db.storage.from_("resumes").upload(storage_path, content)

    # Parse text for AI scoring
    parsed_text = extract_text_from_pdf(io.BytesIO(content))

    # Upsert resume record (one active resume per user for now)
    result = (
        db.table("resumes")
        .upsert({
            "user_id": str(user.id),
            "file_path": storage_path,
            "parsed_text": parsed_text,
        })
        .execute()
    )

    return {"resume_id": result.data[0]["id"], "message": "Resume uploaded successfully."}


@router.post("/score/{resume_id}", response_model=ScoreResponse)
async def score_resume(
    resume_id: UUID,
    body: ScoreRequest,
    user=Depends(get_current_user),
    db=Depends(get_supabase),
):
    """
    Score a resume against live JDs for the given industry.
    Rate limited to 10 calls per user per day (AI calls are expensive).
    """
    await check_rate_limit(user_id=str(user.id), action="resume_score", limit=10)

    # Fetch resume — RLS ensures this belongs to the user
    resume_result = (
        db.table("resumes")
        .select("*")
        .eq("id", str(resume_id))
        .single()
        .execute()
    )
    if not resume_result.data:
        raise HTTPException(404, "Resume not found.")

    resume = resume_result.data
    parsed_text = resume.get("parsed_text", "")
    if not parsed_text:
        raise HTTPException(400, "Resume text could not be extracted. Try re-uploading.")

    # Fetch live JDs from cache
    jd_result = (
        db.table("jd_cache")
        .select("description_text")
        .eq("industry", body.industry)
        .gt("expires_at", datetime.utcnow().isoformat())
        .limit(50)
        .execute()
    )
    jd_texts = [row["description_text"] for row in jd_result.data or []]

    if len(jd_texts) < 5:
        raise HTTPException(
            503,
            f"Not enough live JD data for '{body.industry}' yet. "
            "Try again in a few hours while we scrape more postings."
        )

    # Score via Claude
    result: ResumeScoringResult = scorer.score(
        resume_text=parsed_text,
        jd_texts=jd_texts,
        industry=body.industry,
    )

    # Persist score to database
    scored_at = datetime.utcnow().isoformat()
    db.table("resumes").update({
        "score": result.score.overall,
        "score_breakdown": result.score.model_dump(),
        "gaps": [g.model_dump() for g in result.gaps],
        "last_scored_at": scored_at,
    }).eq("id", str(resume_id)).execute()

    return ScoreResponse(
        resume_id=str(resume_id),
        score=result.score.model_dump(),
        gaps=[g.model_dump() for g in result.gaps],
        top_keywords_missing=result.top_keywords_missing,
        top_keywords_present=result.top_keywords_present,
        interview_questions=result.interview_questions,
        summary=result.summary,
        scored_at=scored_at,
    )


@router.get("/latest")
async def get_latest_resume(
    user=Depends(get_current_user),
    db=Depends(get_supabase),
):
    """Get the user's most recent resume with cached score."""
    result = (
        db.table("resumes")
        .select("id, score, score_breakdown, gaps, last_scored_at, created_at")
        .eq("user_id", str(user.id))
        .order("created_at", desc=True)
        .limit(1)
        .single()
        .execute()
    )
    if not result.data:
        raise HTTPException(404, "No resume uploaded yet.")
    return result.data


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: UUID,
    user=Depends(get_current_user),
    db=Depends(get_supabase),
):
    """Delete a resume and its stored file."""
    resume = (
        db.table("resumes")
        .select("file_path")
        .eq("id", str(resume_id))
        .single()
        .execute()
    )
    if not resume.data:
        raise HTTPException(404, "Resume not found.")

    # Delete from storage
    db.storage.from_("resumes").remove([resume.data["file_path"]])
    # Delete record (RLS ensures ownership)
    db.table("resumes").delete().eq("id", str(resume_id)).execute()
