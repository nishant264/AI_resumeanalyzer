"""
Tests for backend/analyzer.py

Covers:
- Section extraction from resume text
- Skill matching and scoring
- Strength and weakness generation
- Edge cases (empty text, missing sections)
"""

import pytest

from backend.analyzer import (
    ResumeAnalyzer,
    AnalysisResult,
    ResumeSections,
    _extract_sections,
    _compute_skill_score,
    _compute_resume_strength,
    _generate_strengths,
    _generate_weaknesses,
)
from backend.skills_db import SkillsDatabase


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db() -> SkillsDatabase:
    return SkillsDatabase()


@pytest.fixture
def sample_resume() -> str:
    return """John Doe
Software Engineer

SUMMARY
Experienced software engineer with 5 years building web applications.

EDUCATION
B.S. Computer Science, University of Technology, 2019

EXPERIENCE
Senior Developer, Tech Corp (2021-Present)
- Built REST APIs with Python and Django
- Designed SQL database schemas
- Deployed Docker containers on AWS
- Used Git for version control

PROJECTS
Personal Portfolio Website
- Built with React, HTML, CSS, and JavaScript

SKILLS
Python, JavaScript, React, Node.js, SQL, Git, Docker, HTML, CSS
"""


# ---------------------------------------------------------------------------
# Tests: Section extraction
# ---------------------------------------------------------------------------


class TestSectionExtraction:
    """Tests for the _extract_sections function."""

    def test_extracts_education(self, sample_resume: str) -> None:
        sections = _extract_sections(sample_resume)
        assert "University of Technology" in sections.education

    def test_extracts_experience(self, sample_resume: str) -> None:
        sections = _extract_sections(sample_resume)
        assert "Tech Corp" in sections.experience

    def test_extracts_projects(self, sample_resume: str) -> None:
        sections = _extract_sections(sample_resume)
        assert "React" in sections.projects

    def test_extracts_skills_section(self, sample_resume: str) -> None:
        sections = _extract_sections(sample_resume)
        assert "Python" in sections.skills_section

    def test_empty_text_returns_empty_sections(self) -> None:
        sections = _extract_sections("")
        assert sections.education == ""
        assert sections.experience == ""
        assert sections.projects == ""
        assert sections.skills_section == ""

    def test_no_section_headers(self) -> None:
        """Text without section headers should go to 'other'."""
        sections = _extract_sections("Just some random text without headers.")
        assert "random text" in sections.other


# ---------------------------------------------------------------------------
# Tests: Scoring
# ---------------------------------------------------------------------------


class TestScoring:
    """Tests for scoring functions."""

    def test_skill_score_all_matched(self, db: SkillsDatabase) -> None:
        matched = {s.name: 1 for s in db.all_skills}
        score = _compute_skill_score(matched, db)
        assert score == 100.0

    def test_skill_score_half_matched(self, db: SkillsDatabase) -> None:
        matched = {s.name: 1 for i, s in enumerate(db.all_skills) if i % 2 == 0}
        score = _compute_skill_score(matched, db)
        assert score == pytest.approx(50.0, abs=0.1)

    def test_skill_score_none_matched(self, db: SkillsDatabase) -> None:
        score = _compute_skill_score({}, db)
        assert score == 0.0

    def test_resume_strength_max(self, db: SkillsDatabase) -> None:
        """All sections present + full skill coverage should give high score."""
        matched = {s.name: 1 for s in db.all_skills}
        sections = ResumeSections(
            education="B.S. CS",
            experience="Engineer at X\n" * 50,
            projects="Built Y\n" * 20,
            skills_section="Python, SQL",
        )
        score = _compute_resume_strength(matched, sections, db)
        assert score >= 80.0

    def test_resume_strength_min(self, db: SkillsDatabase) -> None:
        """No sections, no skills should give low score."""
        score = _compute_resume_strength({}, ResumeSections(), db)
        assert score == 0.0


# ---------------------------------------------------------------------------
# Tests: Strengths & Weaknesses
# ---------------------------------------------------------------------------


class TestQualitative:
    """Tests for strength and weakness generation."""

    def test_strengths_generated(self, db: SkillsDatabase) -> None:
        strengths = _generate_strengths(
            {"Python": 1}, ResumeSections(experience="Worked at X"),
            db, skill_score=10.0, resume_strength=30.0,
        )
        assert len(strengths) >= 1

    def test_weaknesses_generated(self, db: SkillsDatabase) -> None:
        weaknesses = _generate_weaknesses(
            {}, ["Python", "SQL"], ResumeSections(),
            db, skill_score=0.0, resume_strength=0.0,
        )
        assert len(weaknesses) >= 1
        assert any("skill coverage" in w.lower() for w in weaknesses)

    def test_no_crash_with_empty_sections(self, db: SkillsDatabase) -> None:
        """Strengths/weaknesses should handle empty sections gracefully."""
        strengths = _generate_strengths(
            {}, ResumeSections(), db, skill_score=0.0, resume_strength=0.0,
        )
        weaknesses = _generate_weaknesses(
            {}, [], ResumeSections(), db, skill_score=0.0, resume_strength=0.0,
        )
        assert len(strengths) >= 1
        assert len(weaknesses) >= 1


# ---------------------------------------------------------------------------
# Tests: Integration (ResumeAnalyzer)
# ---------------------------------------------------------------------------


class TestResumeAnalyzer:
    """End-to-end tests for the ResumeAnalyzer class."""

    def test_analyze_returns_result(self, sample_resume: str) -> None:
        analyzer = ResumeAnalyzer()
        result = analyzer.analyze(sample_resume)
        assert isinstance(result, AnalysisResult)
        assert result.resume_strength > 0
        assert result.skill_score > 0

    def test_analyze_with_empty_text(self) -> None:
        analyzer = ResumeAnalyzer()
        result = analyzer.analyze("")
        assert result.resume_strength == 0.0
        assert result.weaknesses == ["No text provided for analysis."]

    def test_analyze_detects_skills(self, sample_resume: str) -> None:
        analyzer = ResumeAnalyzer()
        result = analyzer.analyze(sample_resume)
        # The sample resume mentions Python, SQL, Git, Docker, React, JS, etc.
        assert "Python" in result.matched_skills
        assert "SQL" in result.matched_skills
        assert "Git" in result.matched_skills
        assert result.matched_skills_count >= 4

    def test_analyze_detects_sections(self, sample_resume: str) -> None:
        analyzer = ResumeAnalyzer()
        result = analyzer.analyze(sample_resume)
        assert result.has_education
        assert result.has_experience
        assert result.has_projects
        assert result.has_skills_section
