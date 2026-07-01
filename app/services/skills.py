"""Skill extraction from free text.

A curated dictionary of canonical skills and their aliases is matched against
the text using whole-word regular expressions. This is simple, fast, fully
explainable, and good enough for a focused job-search domain. (A production
system might use an NER model, but the trade-off here favours transparency.)
"""

from __future__ import annotations

import re

# Canonical skill -> list of aliases that should map to it.
SKILL_ALIASES: dict[str, list[str]] = {
    "python": ["python"],
    "java": ["java"],
    "javascript": ["javascript", "js"],
    "typescript": ["typescript", "ts"],
    "sql": ["sql"],
    "postgresql": ["postgresql", "postgres"],
    "mongodb": ["mongodb", "mongo"],
    "fastapi": ["fastapi"],
    "flask": ["flask"],
    "django": ["django"],
    "react": ["react", "react.js", "reactjs"],
    "node": ["node", "node.js", "nodejs"],
    "docker": ["docker"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services"],
    "git": ["git"],
    "rest api": ["rest", "rest api", "restful"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning"],
    "nlp": ["nlp", "natural language processing"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "pytorch": ["pytorch"],
    "tensorflow": ["tensorflow"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "faiss": ["faiss"],
    "llm": ["llm", "llms", "large language model", "large language models"],
}


class SkillExtractor:
    """Extract canonical skills from text using alias matching."""

    @staticmethod
    def extract(text: str) -> list[str]:
        """Return the sorted set of canonical skills found in ``text``."""
        lowered = (text or "").lower()
        found: set[str] = set()

        for canonical, aliases in SKILL_ALIASES.items():
            for alias in aliases:
                pattern = r"\b" + re.escape(alias) + r"\b"
                if re.search(pattern, lowered):
                    found.add(canonical)
                    break

        return sorted(found)
