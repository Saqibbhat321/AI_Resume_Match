"""Resume-to-job matching: skill gap analysis and a match score."""

from __future__ import annotations

from dataclasses import dataclass

from app.services.skills import SkillExtractor


@dataclass
class MatchReport:
    """Result of comparing a resume against a job's required skills."""

    match_score: float
    matched_skills: list[str]
    missing_skills: list[str]


class Matcher:
    """Compare resume skills against a job's required skills."""

    @staticmethod
    def analyze(resume_text: str, job_skills: list[str]) -> MatchReport:
        """Compute matched/missing skills and a percentage match score.

        Args:
            resume_text: Raw resume text.
            job_skills: Canonical skills required by the job.

        Returns:
            A :class:`MatchReport`. ``match_score`` is the percentage of the
            job's skills that appear in the resume (0-100).
        """
        resume_skills = set(SkillExtractor.extract(resume_text))
        required = {s.strip().lower() for s in job_skills if s.strip()}

        matched = sorted(resume_skills & required)
        missing = sorted(required - resume_skills)

        score = round(100 * len(matched) / len(required), 1) if required else 0.0

        return MatchReport(
            match_score=score,
            matched_skills=matched,
            missing_skills=missing,
        )
