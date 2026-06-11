"""
Tests for backend/skills_db.py

Covers:
- SkillsDatabase loads the JSON file correctly
- Skill matching (find_matched_skills) returns expected results
- Missing skills detection
- Category filtering
- Fallback to defaults when JSON is missing
"""

import json
import tempfile
from pathlib import Path

import pytest

from backend.skills_db import SkillsDatabase, Skill


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def db() -> SkillsDatabase:
    """Return a fresh SkillsDatabase loaded from the real JSON file."""
    return SkillsDatabase()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestSkillsDatabase:
    """Test suite for SkillsDatabase loading, matching, and queries."""

    def test_loaded_all_skills(self, db: SkillsDatabase) -> None:
        """The database should contain exactly 12 skills."""
        assert len(db.all_skills) == 12

    def test_skill_names_are_present(self, db: SkillsDatabase) -> None:
        """All expected skill canonical names should be present."""
        names = db.skill_names
        for expected in ["Python", "SQL", "Java", "JavaScript",
                         "HTML", "CSS", "React", "Node.js",
                         "Machine Learning", "Data Structures and Algorithms",
                         "Git", "Docker"]:
            assert expected in names, f"Missing skill: {expected}"

    def test_find_matched_skills_python(self, db: SkillsDatabase) -> None:
        """Text containing 'Python' should match the Python skill."""
        matches = db.find_matched_skills("I know Python and Django")
        assert "Python" in matches
        assert matches["Python"] >= 1

    def test_find_matched_skills_multiple(self, db: SkillsDatabase) -> None:
        """Text with multiple skills should match all of them."""
        text = "Experienced in Python, SQL, and React"
        matches = db.find_matched_skills(text)
        assert "Python" in matches
        assert "SQL" in matches
        assert "React" in matches

    def test_no_skills_in_empty_text(self, db: SkillsDatabase) -> None:
        """Empty text should return an empty dict."""
        assert db.find_matched_skills("") == {}

    def test_no_skills_in_unrelated_text(self, db: SkillsDatabase) -> None:
        """Text with no tech terms should return an empty dict."""
        assert db.find_matched_skills("I enjoy cooking and hiking.") == {}

    def test_get_missing_skills(self, db: SkillsDatabase) -> None:
        """Only matched skills should be excluded from missing list."""
        matched = {"Python": 1, "SQL": 1}
        missing = db.get_missing_skills(matched)
        assert "Python" not in missing
        assert "SQL" not in missing
        assert "Java" in missing
        assert len(missing) == 10  # 12 - 2 matched

    def test_categories(self, db: SkillsDatabase) -> None:
        """Categories should be returned as distinct values."""
        cats = db.categories
        assert "Programming Languages" in cats
        assert "Databases" in cats
        assert "Frontend" in cats

    def test_get_skills_by_category(self, db: SkillsDatabase) -> None:
        """Category filter should return correct skills."""
        frontend = db.get_skills_by_category("Frontend")
        names = [s.name for s in frontend]
        assert "HTML" in names
        assert "CSS" in names
        assert "Python" not in names

    def test_get_skill_by_name(self, db: SkillsDatabase) -> None:
        """Lookup by canonical name should return the Skill object."""
        skill = db.get_skill_by_name("Git")
        assert skill is not None
        assert skill.name == "Git"
        assert "github" in skill.aliases

    def test_get_skill_by_name_nonexistent(self, db: SkillsDatabase) -> None:
        """Lookup for a non-existent skill should return None."""
        assert db.get_skill_by_name("Cobol") is None

    def test_fallback_loads_defaults(self) -> None:
        """When JSON is missing, the database should fall back to defaults."""
        with tempfile.TemporaryDirectory() as tmp:
            fake_path = Path(tmp) / "nonexistent.json"
            db = SkillsDatabase(db_path=fake_path)
            assert len(db.all_skills) == 12
            assert "Python" in db.skill_names

    def test_custom_json_load(self) -> None:
        """A custom JSON file should override defaults."""
        custom = {
            "skills": [
                {
                    "name": "CustomLang",
                    "aliases": ["cl"],
                    "related_terms": ["foo"],
                    "category": "Custom",
                }
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.json"
            path.write_text(json.dumps(custom))
            db = SkillsDatabase(db_path=path)
            assert len(db.all_skills) == 1
            assert db.all_skills[0].name == "CustomLang"

    def test_skill_repr(self) -> None:
        """Skill repr should be informative."""
        s = Skill("Test", ["t"], ["x"], "Cat")
        assert "Test" in repr(s)
        assert "Cat" in repr(s)
