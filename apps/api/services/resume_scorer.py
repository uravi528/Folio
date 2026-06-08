"""
resume_scorer.py

The core AI engine for folio's resume coach.
Takes a parsed resume + a batch of live JDs and returns
a structured score with actionable gaps.

Called by: routers/resume.py
"""

import json
import re
from typing import Optional
import anthropic
from pydantic import BaseModel


# ── Output models ──────────────────────────────────────────────────────────────

class ResumeGap(BaseModel):
    severity: str          # "critical" | "warning" | "positive"
    category: str          # "keywords" | "impact" | "format" | "certs" | "projects"
    message: str           # Human-readable finding
    suggestion: str        # Concrete fix
    jd_evidence: str       # Which JDs triggered this finding


class ResumeScoreBreakdown(BaseModel):
    keywords: int          # 0-100: keyword match vs target JDs
    impact: int            # 0-100: quantified achievements present
    format: int            # 0-100: structure, length, links
    projects: int          # 0-100: project quality and relevance
    overall: int           # Weighted average


class ResumeScoringResult(BaseModel):
    score: ResumeScoreBreakdown
    gaps: list[ResumeGap]
    top_keywords_missing: list[str]
    top_keywords_present: list[str]
    interview_questions: list[str]   # Top 3 from live JDs this week
    summary: str                     # 1-2 sentence plain-English verdict


# ── Scorer ─────────────────────────────────────────────────────────────────────

class ResumeScorer:
    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = "claude-opus-4-6"

    def score(
        self,
        resume_text: str,
        jd_texts: list[str],
        industry: str,
        max_jds: int = 30,
    ) -> ResumeScoringResult:
        """
        Score a resume against a list of live job descriptions.

        Args:
            resume_text:  Plain text extracted from the user's PDF
            jd_texts:     List of JD plain texts from the JD cache
            industry:     Target industry slug e.g. "cybersecurity"
            max_jds:      Cap JDs sent to Claude to control token usage

        Returns:
            ResumeScoringResult with score, gaps, and suggestions
        """
        jd_sample = jd_texts[:max_jds]
        jd_block = "\n\n---\n\n".join(
            f"JD {i+1}:\n{jd}" for i, jd in enumerate(jd_sample)
        )

        prompt = self._build_prompt(resume_text, jd_block, industry, len(jd_sample))
        raw = self._call_claude(prompt)
        return self._parse_response(raw)

    def _build_prompt(
        self,
        resume_text: str,
        jd_block: str,
        industry: str,
        jd_count: int,
    ) -> str:
        return f"""You are an expert career coach specializing in {industry} hiring.

You will score a resume against {jd_count} real, current job descriptions from the {industry} industry.

Your job is to give a student honest, specific, actionable feedback — not generic advice.

## Resume to evaluate

<resume>
{resume_text}
</resume>

## Live job descriptions (sample of {jd_count})

<job_descriptions>
{jd_block}
</job_descriptions>

## Instructions

Analyze the resume against these JDs and return a JSON object with this exact structure:

{{
  "score": {{
    "keywords": <0-100 int>,
    "impact": <0-100 int>,
    "format": <0-100 int>,
    "projects": <0-100 int>,
    "overall": <0-100 int weighted average>
  }},
  "gaps": [
    {{
      "severity": "critical" | "warning" | "positive",
      "category": "keywords" | "impact" | "format" | "certs" | "projects",
      "message": "<what the issue is, 1 sentence>",
      "suggestion": "<exact concrete fix, 1-2 sentences>",
      "jd_evidence": "<which JDs or how many JDs flagged this>"
    }}
  ],
  "top_keywords_missing": ["<keyword>", ...],
  "top_keywords_present": ["<keyword>", ...],
  "interview_questions": ["<question>", "<question>", "<question>"],
  "summary": "<1-2 sentence plain English verdict>"
}}

Scoring rubric:
- keywords: what % of the top 20 keywords across JDs appear on this resume
- impact: does the resume use numbers, outcomes, scope? (e.g. "scanned 3 targets" vs "performed scans")
- format: is it well-structured, has GitHub/links, appropriate length, no walls of text
- projects: are projects described with context (problem → action → outcome) and are they relevant to target JDs
- overall: weight keywords 30%, impact 30%, projects 25%, format 15%

For gaps:
- include 2-4 critical issues, 2-3 warnings, and 1-2 positives
- be specific — reference actual resume content and actual JD requirements
- suggestions must be actionable ("Add 'AWS Security' to skills section" not "improve your skills")

For interview_questions: pull the 3 most common questions appearing in these JDs.

Return ONLY the JSON object, no preamble, no markdown fences.
"""

    def _call_claude(self, prompt: str) -> str:
        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def _parse_response(self, raw: str) -> ResumeScoringResult:
        # Strip any accidental markdown fences
        clean = re.sub(r"```json|```", "", raw).strip()
        data = json.loads(clean)

        return ResumeScoringResult(
            score=ResumeScoreBreakdown(**data["score"]),
            gaps=[ResumeGap(**g) for g in data["gaps"]],
            top_keywords_missing=data["top_keywords_missing"],
            top_keywords_present=data["top_keywords_present"],
            interview_questions=data["interview_questions"],
            summary=data["summary"],
        )


# ── Case study writer (bonus AI feature) ──────────────────────────────────────

class CaseStudyWriter:
    """
    Turns a raw project description into a polished portfolio case study.
    Called when user clicks "AI: write a case study" in the project vault.
    """

    def __init__(self, api_key: str):
        self.client = anthropic.Anthropic(api_key=api_key)

    def write(
        self,
        title: str,
        raw_description: str,
        tools: list[str],
        industry: str,
    ) -> str:
        """Returns a polished markdown case study."""

        prompt = f"""Write a concise, compelling portfolio case study for this project.

Project title: {title}
Tools used: {", ".join(tools)}
Target industry: {industry}
Raw description: {raw_description}

Format:
## {title}

**The problem**
[1-2 sentences on what you were trying to do or discover]

**What I did**
[3-4 bullet points — concrete actions, not vague tasks]

**Outcome**
[1-2 sentences with measurable results if possible]

**Tools:** {", ".join(tools)}

Rules:
- Write in first person
- Be specific — name the tools, the targets, the findings
- Avoid buzzwords ("leveraged", "utilized", "deep dive")
- If numbers aren't in the raw description, omit them — don't invent them
- Keep it under 150 words total

Return only the markdown, no preamble.
"""
        message = self.client.messages.create(
            model="claude-opus-4-6",
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
