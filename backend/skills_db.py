"""
Skills Database

Loads, manages, and matches skills against a structured JSON database.
Provides:

- Loading skills from the JSON data file
- Fuzzy matching of skill names against text using phrase matching
- Classification of skills by category
"""

import json
import logging
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Default path to the skills database JSON file
_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "skills_database.json"


class Skill:
    """Represents a single skill entry with its metadata."""

    def __init__(
        self,
        name: str,
        aliases: list[str],
        related_terms: list[str],
        category: str,
    ) -> None:
        self.name = name
        self.aliases = aliases
        self.related_terms = related_terms
        self.category = category

    def __repr__(self) -> str:
        return f"Skill(name='{self.name}', category='{self.category}')"


class SkillsDatabase:
    """Loads, stores, and matches skills from a JSON database."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = db_path or _DEFAULT_DB_PATH
        self._skills: list[Skill] = []
        self._compiled_patterns: Optional[list[tuple[re.Pattern, str]]] = None
        self._load()

    def _load(self) -> None:
        """Load skills from the JSON database file."""
        if not self.db_path.exists():
            logger.warning("Skills database not found at %s. Loading defaults.", self.db_path)
            self._load_defaults()
            return

        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            self._skills = [
                Skill(
                    name=entry["name"],
                    aliases=[a.lower() for a in entry.get("aliases", [])],
                    related_terms=[t.lower() for t in entry.get("related_terms", [])],
                    category=entry.get("category", "Uncategorized"),
                )
                for entry in data.get("skills", [])
            ]
            logger.info("Loaded %d skills from database.", len(self._skills))
        except (json.JSONDecodeError, KeyError, IOError) as exc:
            logger.error("Failed to load skills database: %s. Using defaults.", exc)
            self._load_defaults()

    def _load_defaults(self) -> None:
        """Fallback with hardcoded skills if JSON file is unavailable."""
        self._skills = [
            Skill("Python", ["python", "python3"], ["django", "flask"], "Programming Languages"),
            Skill("SQL", ["sql", "mysql", "postgresql"], ["database", "query"], "Databases"),
            Skill("Java", ["java", "spring"], ["jvm", "microservices"], "Programming Languages"),
            Skill("JavaScript", ["javascript", "js", "node.js"], ["typescript", "npm"], "Programming Languages"),
            Skill("HTML", ["html", "html5"], ["dom", "web"], "Frontend"),
            Skill("CSS", ["css", "css3"], ["sass", "flexbox"], "Frontend"),
            Skill("React", ["react", "reactjs"], ["hooks", "redux"], "Frontend Frameworks"),
            Skill("Node.js", ["node.js", "nodejs", "node"], ["express", "npm"], "Backend"),
            Skill("Machine Learning", ["machine learning", "ml", "deep learning"], ["neural network", "tensorflow"], "Data Science & AI"),
            Skill("Data Structures and Algorithms", ["data structures", "algorithms", "dsa"], ["array", "sorting"], "Computer Science Fundamentals"),
            Skill("Git", ["git", "github"], ["commit", "branch"], "Dev Tools"),
            Skill("Docker", ["docker", "container"], ["kubernetes", "containerization"], "DevOps & Cloud"),
        ]
        logger.info("Loaded %d default skills (fallback).", len(self._skills))

    @property
    def all_skills(self) -> list[Skill]:
        """Return all loaded skills."""
        return list(self._skills)

    @property
    def skill_names(self) -> list[str]:
        """Return the canonical names of all skills."""
        return [s.name for s in self._skills]

    @property
    def categories(self) -> list[str]:
        """Return the distinct skill categories present."""
        cats: list[str] = []
        seen: set[str] = set()
        for s in self._skills:
            if s.category not in seen:
                seen.add(s.category)
                cats.append(s.category)
        return cats

    def _build_compiled_patterns(self) -> list[tuple[re.Pattern, str]]:
        """
        Build (and cache) a list of compiled regex patterns for all skill
        aliases and related terms. Each entry is a
        (compiled_regex, skill_name) tuple.
        """
        if self._compiled_patterns is not None:
            return self._compiled_patterns

        patterns: list[tuple[re.Pattern, str]] = []
        for skill in self._skills:
            # Combine all searchable terms (name, aliases, related_terms)
            all_terms = [skill.name.lower()] + skill.aliases + skill.related_terms
            # Remove duplicates while preserving order
            seen_terms: set[str] = set()
            unique_terms: list[str] = []
            for term in all_terms:
                if term not in seen_terms:
                    seen_terms.add(term)
                    unique_terms.append(term)

            for term in unique_terms:
                # Use word-boundary regex for accurate matching
                pattern = re.compile(
                    r"(?<!\w)" + re.escape(term) + r"(?!\w)",
                    re.IGNORECASE,
                )
                patterns.append((pattern, skill.name))

        self._compiled_patterns = patterns
        return patterns

    def find_matched_skills(self, text: str) -> dict[str, int]:
        """
        Find which skills from the database appear in the given text.

        Returns a dictionary mapping skill name -> count of occurrences.
        """
        if not text:
            return {}

        patterns = self._build_compiled_patterns()
        matches: dict[str, int] = {}

        for pattern, skill_name in patterns:
            found = pattern.findall(text)
            if found:
                matches[skill_name] = matches.get(skill_name, 0) + len(found)

        return matches

    def get_missing_skills(self, matched: dict[str, int]) -> list[str]:
        """
        Return the canonical names of skills that were NOT found in the text.
        """
        return [s.name for s in self._skills if s.name not in matched]

    def get_skill_by_name(self, name: str) -> Optional[Skill]:
        """Look up a Skill object by its canonical name."""
        for s in self._skills:
            if s.name.lower() == name.lower():
                return s
        return None

    def get_skills_by_category(self, category: str) -> list[Skill]:
        """Return all skills belonging to the given category."""
        return [s for s in self._skills if s.category.lower() == category.lower()]
