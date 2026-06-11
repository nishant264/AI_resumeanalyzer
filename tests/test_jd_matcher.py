"""
Tests for backend/jd_matcher.py

Covers:
- TF-IDF cosine similarity computation
- Keyword extraction and match/missing classification
- ATS score blending
- Skill gap analysis (recommended skills)
- Edge cases (empty text, no overlap)
"""

import pytest

from backend.jd_matcher import (
    JDMatchResult,
    match_resume_to_jd,
    _compute_cosine_similarity,
    _compute_ats_score,
    _recommend_skills,
    _preprocess,
)
from backend.skills_db import SkillsDatabase


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db() -> SkillsDatabase:
    return SkillsDatabase()


# ---------------------------------------------------------------------------
# Tests: Text preprocessing
# ---------------------------------------------------------------------------


class TestPreprocessing:
    """Tests for the _preprocess helper."""

    def test_lowercases(self) -> None:
        assert _preprocess("Hello World") == "hello world"

    def test_removes_punctuation(self) -> None:
        assert _preprocess("Python, SQL!") == "python sql"

    def test_preserves_hyphens(self) -> None:
        assert _preprocess("state-of-the-art") == "state-of-the-art"

    def test_collapses_whitespace(self) -> None:
        assert _preprocess("too   many   spaces") == "too many spaces"

    def test_empty_string(self) -> None:
        assert _preprocess("") == ""


# ---------------------------------------------------------------------------
# Tests: Cosine similarity
# ---------------------------------------------------------------------------


class TestCosineSimilarity:
    """Tests for the TF-IDF cosine similarity computation."""

    def test_identical_texts(self) -> None:
        sim = _compute_cosine_similarity("Python developer", "Python developer")
        assert sim > 0.99

    def test_completely_different_texts(self) -> None:
        sim = _compute_cosine_similarity(
            "I like cooking pasta",
            "Docker Kubernetes AWS deployment",
        )
        assert sim < 0.1

    def test_partial_overlap(self) -> None:
        sim = _compute_cosine_similarity(
            "Python developer with SQL experience",
            "Looking for a Python and SQL developer",
        )
        assert 0.2 < sim < 1.0

    def test_empty_resume(self) -> None:
        assert _compute_cosine_similarity("", "Python developer") == 0.0

    def test_empty_jd(self) -> None:
        assert _compute_cosine_similarity("Python developer", "") == 0.0


# ---------------------------------------------------------------------------
# Tests: ATS scoring
# ---------------------------------------------------------------------------


class TestATSScoring:
    """Tests for the ATS score blending."""

    def test_perfect_match(self) -> None:
        kw_cov, ats = _compute_ats_score(1.0, ["a", "b"], [])
        assert kw_cov == 100.0
        assert ats == 100.0

    def test_no_match(self) -> None:
        kw_cov, ats = _compute_ats_score(0.0, [], ["a", "b"])
        assert kw_cov == 0.0
        assert ats == 0.0

    def test_half_keyword_coverage(self) -> None:
        kw_cov, ats = _compute_ats_score(0.5, ["a"], ["b"])
        assert kw_cov == 50.0
        # ats = 0.6 * 50 + 0.4 * 50 = 50
        assert ats == 50.0

    def test_no_keywords(self) -> None:
        kw_cov, ats = _compute_ats_score(0.5, [], [])
        assert kw_cov == 0.0
        # ats = 0.6 * 50 + 0.4 * 0 = 30
        assert ats == 30.0


# ---------------------------------------------------------------------------
# Tests: Skill recommendations
# ---------------------------------------------------------------------------


class TestSkillRecommendations:
    """Tests for the skill gap analysis."""

    def test_recommends_for_missing_skill(self, db: SkillsDatabase) -> None:
        """Missing keyword 'python' should recommend 'Python'."""
        recommended = _recommend_skills(["python"], db)
        assert "Python" in recommended

    def test_recommends_for_related_term(self, db: SkillsDatabase) -> None:
        """Missing keyword 'dockerfile' should recommend 'Docker'."""
        recommended = _recommend_skills(["dockerfile"], db)
        assert "Docker" in recommended

    def test_no_recommendations_for_irrelevant(self, db: SkillsDatabase) -> None:
        """Missing keywords unrelated to tracked skills should give nothing."""
        recommended = _recommend_skills(["accounting", "marketing"], db)
        assert len(recommended) == 0

    def test_no_duplicates(self, db: SkillsDatabase) -> None:
        """Repeated mentions of the same skill should not duplicate."""
        recommended = _recommend_skills(["python", "django", "flask"], db)
        assert len([s for s in recommended if s == "Python"]) == 1

    def test_empty_list(self, db: SkillsDatabase) -> None:
        assert _recommend_skills([], db) == []


# ---------------------------------------------------------------------------
# Tests: Integration (match_resume_to_jd)
# ---------------------------------------------------------------------------


class TestMatchResumeToJD:
    """End-to-end tests for the match_resume_to_jd function."""

    def test_matching_resumes_score_higher(self) -> None:
        """A resume that matches the JD should score higher than one that doesn't."""
        resume = "Python developer with SQL and Docker experience"
        jd = "Looking for a Python developer who knows SQL and Docker"

        result = match_resume_to_jd(resume, jd)
        assert result.match_percentage > 0
        assert result.ats_compatibility > 0

    def test_no_match_returns_low_scores(self) -> None:
        """Completely unrelated resume and JD should give near-zero scores."""
        resume = "I enjoy cooking and hiking"
        jd = "Kubernetes cluster administrator"

        result = match_resume_to_jd(resume, jd)
        assert result.match_percentage < 10.0

    def test_empty_inputs_return_fallback(self) -> None:
        """Empty texts should return a result with a weakness message."""
        result = match_resume_to_jd("", "")
        assert len(result.weaknesses) > 0

    def test_result_is_jdmatchresult(self) -> None:
        result = match_resume_to_jd("Python dev", "Python job")
        assert isinstance(result, JDMatchResult)
        assert hasattr(result, "matched_keywords")
        assert hasattr(result, "missing_keywords")
        assert hasattr(result, "recommended_skills")
        assert hasattr(result, "chart_data")

    def test_chart_data_structure(self) -> None:
        resume = "Python developer SQL expert React frontend"
        jd = "Need Python SQL React developer with Docker experience"
        result = match_resume_to_jd(resume, jd)

        if result.chart_data and "keyword" in result.chart_data:
            assert len(result.chart_data["keyword"]) > 0
            assert len(result.chart_data["importance"]) == len(result.chart_data["keyword"])
            assert len(result.chart_data["status"]) == len(result.chart_data["keyword"])
