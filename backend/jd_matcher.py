"""
Job Description Matcher

Compares a resume against a job description using:
- TF-IDF vectorization and cosine similarity for overall match
- Keyword extraction and coverage analysis
- ATS compatibility scoring (blended metric)
- Skill gap analysis using the skills database

All computation is local — no paid APIs.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.skills_db import SkillsDatabase

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# Number of top keywords to extract from the JD
_TOP_KEYWORDS_COUNT: int = 30

# Minimum word length for a keyword to be considered
_MIN_KEYWORD_LENGTH: int = 3

# Weights for ATS score blending
_ATS_COSINE_WEIGHT: float = 0.60
_ATS_KEYWORD_WEIGHT: float = 0.40

# Shared TF-IDF vectorizer configuration
_VECTORIZER_KWARGS: dict = {
    "analyzer": "word",
    "token_pattern": r"(?u)\b\w\w+\b",
    "stop_words": "english",
    "ngram_range": (1, 2),
    "max_features": 500,
}


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class JDMatchResult:
    """Result of comparing a resume against a job description."""

    # --- Overall scores ---
    match_percentage: float = 0.0           # 0–100 based on cosine similarity
    ats_compatibility: float = 0.0          # 0–100 blended score
    keyword_coverage: float = 0.0           # 0–100 percentage of JD keywords found

    # --- Keyword breakdown ---
    matched_keywords: list[str] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)
    top_jd_keywords: list[tuple[str, float]] = field(default_factory=list)

    # --- Skill gap analysis ---
    recommended_skills: list[str] = field(default_factory=list)

    # --- Error fallback ---
    weaknesses: list[str] = field(default_factory=list)

    # --- Raw data for charts ---
    chart_data: Optional[dict] = field(default=None)


# ---------------------------------------------------------------------------
# Text preprocessing
# ---------------------------------------------------------------------------

def _preprocess(text: str) -> str:
    """
    Clean and normalise text for TF-IDF vectorisation.

    - Lowercases
    - Removes punctuation (keeps hyphens in compound terms)
    - Collapses whitespace
    - Strips leading/trailing space
    """
    if not text:
        return ""

    text = text.lower()
    # Replace punctuation (except hyphens within words) with spaces
    text = re.sub(r"[^\w\s-]", " ", text)
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Keyword extraction
# ---------------------------------------------------------------------------

def _extract_top_keywords(
    jd_text: str,
    resume_text: str,
    top_n: int = _TOP_KEYWORDS_COUNT,
) -> tuple[list[tuple[str, float]], list[str], list[str]]:
    """
    Extract the top-N most important keywords from the JD using TF-IDF,
    then determine which appear in the resume.

    Returns:
        (top_jd_keywords, matched_keywords, missing_keywords)
    """
    processed_jd = _preprocess(jd_text)
    processed_resume = _preprocess(resume_text)

    if not processed_jd:
        return [], [], []

    try:
        # Fit TF-IDF on the JD alone to identify its distinctive terms
        vectorizer = TfidfVectorizer(**_VECTORIZER_KWARGS)

        tfidf_matrix = vectorizer.fit_transform([processed_jd])
        feature_names = vectorizer.get_feature_names_out()
        scores = tfidf_matrix.toarray()[0]

        # Zip feature names with their TF-IDF scores and sort descending
        scored: list[tuple[str, float]] = list(zip(feature_names, scores))
        scored.sort(key=lambda x: x[1], reverse=True)

        # Filter out very short tokens and low-score noise
        filtered = [
            (term, score)
            for term, score in scored
            if len(term) >= _MIN_KEYWORD_LENGTH and score > 0.01
        ]

        top_keywords = filtered[:top_n]
        top_terms = [kw for kw, _ in top_keywords]

        # Determine which keywords appear in the resume
        resume_lower = processed_resume
        matched: list[str] = []
        missing: list[str] = []

        for term in top_terms:
            # Check for whole-word match (respects word boundaries)
            pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
            if pattern.search(resume_lower):
                matched.append(term)
            else:
                missing.append(term)

        return top_keywords, matched, missing

    except Exception as exc:
        logger.warning("Keyword extraction failed: %s", exc)
        return [], [], []


# ---------------------------------------------------------------------------
# TF-IDF similarity
# ---------------------------------------------------------------------------

def _compute_cosine_similarity(resume: str, jd: str) -> float:
    """
    Compute cosine similarity between resume and JD texts using TF-IDF.

    Returns a value between 0.0 and 1.0.
    """
    processed_resume = _preprocess(resume)
    processed_jd = _preprocess(jd)

    if not processed_resume or not processed_jd:
        return 0.0

    try:
        vectorizer = TfidfVectorizer(**_VECTORIZER_KWARGS)

        tfidf_matrix = vectorizer.fit_transform([processed_resume, processed_jd])
        sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
        return float(sim[0][0])

    except Exception as exc:
        logger.warning("Cosine similarity computation failed: %s", exc)
        return 0.0


# ---------------------------------------------------------------------------
# ATS scoring
# ---------------------------------------------------------------------------

def _compute_ats_score(
    cosine_sim: float,
    matched_keywords: list[str],
    missing_keywords: list[str],
) -> tuple[float, float]:
    """
    Compute ATS compatibility score and keyword coverage.

    ATS score is a weighted blend of:
    - 60 % cosine similarity
    - 40 % keyword coverage

    Keyword coverage = matched / (matched + missing) * 100.

    Returns:
        (keyword_coverage_percent, ats_score)
    """
    total_keywords = len(matched_keywords) + len(missing_keywords)
    if total_keywords == 0:
        keyword_coverage = 0.0
    else:
        keyword_coverage = (len(matched_keywords) / total_keywords) * 100.0

    ats_score = (
        _ATS_COSINE_WEIGHT * (cosine_sim * 100.0)
        + _ATS_KEYWORD_WEIGHT * keyword_coverage
    )

    return round(keyword_coverage, 1), round(min(ats_score, 100.0), 1)


# ---------------------------------------------------------------------------
# Skill gap analysis
# ---------------------------------------------------------------------------

def _recommend_skills(
    missing_keywords: list[str],
    skills_db: SkillsDatabase,
) -> list[str]:
    """
    Cross-reference missing JD keywords against the skills database to
    suggest skills the candidate should learn.

    Returns a list of recommended skill names.
    """
    if not missing_keywords:
        return []

    recommended: list[str] = []
    seen: set[str] = set()

    # Flatten all skill-related terms from the database
    skill_terms: dict[str, str] = {}  # lowercase term -> canonical skill name
    for skill in skills_db.all_skills:
        all_terms = (
            [skill.name.lower()]
            + [a.lower() for a in skill.aliases]
            + [t.lower() for t in skill.related_terms]
        )
        for term in all_terms:
            skill_terms[term] = skill.name

    for kw in missing_keywords:
        kw_lower = kw.lower().strip()
        # Direct match
        if kw_lower in skill_terms and skill_terms[kw_lower] not in seen:
            recommended.append(skill_terms[kw_lower])
            seen.add(skill_terms[kw_lower])
        # Partial match (keyword is a substring of a skill term or vice versa)
        for term, skill_name in skill_terms.items():
            if skill_name not in seen and (
                kw_lower in term or term in kw_lower
            ):
                recommended.append(skill_name)
                seen.add(skill_name)

    return recommended


# ---------------------------------------------------------------------------
# Chart data preparation
# ---------------------------------------------------------------------------

def _prepare_chart_data(
    top_jd_keywords: list[tuple[str, float]],
    matched_keywords: set[str],
) -> dict:
    """
    Prepare data for a Streamlit bar chart showing keyword importance
    with match status colour-coding.
    """
    keywords: list[str] = []
    importance: list[float] = []
    status: list[str] = []

    for term, score in top_jd_keywords:
        keywords.append(term)
        importance.append(round(score, 4))
        status.append("Matched" if term in matched_keywords else "Missing")

    return {
        "keyword": keywords,
        "importance": importance,
        "status": status,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def match_resume_to_jd(
    resume_text: str,
    jd_text: str,
    skills_db: Optional[SkillsDatabase] = None,
) -> JDMatchResult:
    """
    Compare a resume against a job description and return structured results.

    Args:
        resume_text: Cleaned text extracted from the resume PDF.
        jd_text: Raw job description text pasted by the user.
        skills_db: Optional SkillsDatabase instance (created fresh if absent).

    Returns:
        A JDMatchResult dataclass with scores, keyword breakdown, and
        recommendations.
    """
    if not resume_text or not jd_text:
        return JDMatchResult(
            weaknesses=["Both resume and job description text are required."],
        )

    db = skills_db or SkillsDatabase()

    # --- Step 1: Cosine similarity ---
    cosine_sim = _compute_cosine_similarity(resume_text, jd_text)
    match_pct = round(cosine_sim * 100.0, 1)

    # --- Step 2: Keyword extraction ---
    top_keywords, matched, missing = _extract_top_keywords(jd_text, resume_text)

    # --- Step 3: ATS scoring ---
    kw_coverage, ats_score = _compute_ats_score(cosine_sim, matched, missing)

    # --- Step 4: Skill gap analysis ---
    recommended = _recommend_skills(missing, db)

    # --- Step 5: Chart data ---
    chart = _prepare_chart_data(top_keywords, set(matched))

    return JDMatchResult(
        match_percentage=match_pct,
        ats_compatibility=ats_score,
        keyword_coverage=kw_coverage,
        matched_keywords=matched,
        missing_keywords=missing,
        top_jd_keywords=top_keywords,
        recommended_skills=recommended,
        chart_data=chart,
    )
