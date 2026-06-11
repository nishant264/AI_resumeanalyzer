"""
Resume Analyzer

Core analysis engine that uses spaCy and rule-based NLP to:
- Extract resume sections (education, experience, projects, skills)
- Match skills against a structured database
- Compute skill and resume strength scores
- Identify strengths, weaknesses, and missing skills

All analysis is local — no paid APIs are used.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

import spacy
from spacy.matcher import PhraseMatcher

from backend.skills_db import SkillsDatabase

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

@dataclass
class ResumeSections:
    """Extracted sections from a resume."""
    education: str = ""
    experience: str = ""
    projects: str = ""
    skills_section: str = ""
    other: str = ""


@dataclass
class AnalysisResult:
    """Complete result of a resume analysis."""
    # --- Matched & missing skills ---
    matched_skills: dict[str, int] = field(default_factory=dict)

    # --- Scores ---
    skill_score: float = 0.0          # percentage of known skills matched (0–100)
    resume_strength: float = 0.0      # overall resume strength (0–100)

    # --- Section presence ---
    has_education: bool = False
    has_experience: bool = False
    has_projects: bool = False
    has_skills_section: bool = False

    # --- Extracted content ---
    sections: ResumeSections = field(default_factory=ResumeSections)

    # --- Qualitative feedback ---
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    missing_skills_list: list[str] = field(default_factory=list)

    @property
    def matched_skills_count(self) -> int:
        return len(self.matched_skills)


# ---------------------------------------------------------------------------
# Section header patterns (rule-based)
# ---------------------------------------------------------------------------

_SECTION_HEADERS: dict[str, list[re.Pattern]] = {
    "education": [
        re.compile(r"(?i)\b(education|academic background|educational qualification|academic history)\b"),
    ],
    "experience": [
        re.compile(r"(?i)\b(experience|work experience|professional experience|employment|work history)\b"),
    ],
    "projects": [
        re.compile(r"(?i)\b(projects?|personal projects?|academic projects?|key projects?|project experience)\b"),
    ],
    "skills_section": [
        re.compile(r"(?i)\b(skills|technical skills|core competencies|skills & expertise|technologies?|tech stack|proficiencies)\b"),
    ],
}

# All section headers combined for ordering
_ALL_SECTION_PATTERNS: list[tuple[str, re.Pattern]] = [
    (name, pat)
    for name, patterns in _SECTION_HEADERS.items()
    for pat in patterns
]


# ---------------------------------------------------------------------------
# spaCy model loading
# ---------------------------------------------------------------------------

def _load_spacy_model() -> Optional[spacy.Language]:
    """Load the spaCy English model, attempting download if missing."""
    model_name = "en_core_web_sm"
    try:
        nlp = spacy.load(model_name)
        logger.info("spaCy model '%s' loaded.", model_name)
        return nlp
    except OSError:
        logger.warning(
            "spaCy model '%s' not found. Attempting download...", model_name
        )
        try:
            from spacy.cli import download
            download(model_name)
            nlp = spacy.load(model_name)
            logger.info("spaCy model '%s' downloaded and loaded.", model_name)
            return nlp
        except Exception as exc:
            logger.error("Failed to download spaCy model: %s", exc)
            return None


# ---------------------------------------------------------------------------
# Section extraction
# ---------------------------------------------------------------------------

def _extract_sections(text: str) -> ResumeSections:
    """
    Use rule-based header detection to split a resume into sections.

    The algorithm:
    1. Find all section header matches with their positions.
    2. Sort by position.
    3. Assign content between headers to the appropriate section.
    """
    if not text:
        return ResumeSections()

    # Find all header matches
    matches: list[tuple[str, int]] = []  # (section_name, start_position)
    for section_name, pattern in _ALL_SECTION_PATTERNS:
        for m in pattern.finditer(text):
            matches.append((section_name, m.start()))

    # Deduplicate by retaining the first occurrence per section name
    seen_sections: set[str] = set()
    unique_matches: list[tuple[str, int]] = []
    for section_name, pos in sorted(matches, key=lambda x: x[1]):
        if section_name not in seen_sections:
            seen_sections.add(section_name)
            unique_matches.append((section_name, pos))

    if not unique_matches:
        # No sections detected — return all text as "other"
        return ResumeSections(other=text)

    sections = ResumeSections()

    # Content before first section goes to "other"
    first_pos = unique_matches[0][1]
    if first_pos > 0:
        sections.other = text[:first_pos].strip()

    # Extract content between headers
    for i, (sec_name, start_pos) in enumerate(unique_matches):
        end_pos = unique_matches[i + 1][1] if i + 1 < len(unique_matches) else len(text)
        content = text[start_pos:end_pos].strip()
        setattr(sections, sec_name, content)

    return sections


# ---------------------------------------------------------------------------
# Skill extraction using spaCy PhraseMatcher
# ---------------------------------------------------------------------------

def _extract_skills_spacy(
    text: str,
    nlp: spacy.Language,
    skills_db: SkillsDatabase,
) -> dict[str, int]:
    """
    Use spaCy's PhraseMatcher to find skill mentions in the text.

    Falls back to the regex-based matcher from SkillsDatabase if spaCy
    processing fails.
    """
    if not text:
        return {}

    try:
        doc = nlp(text.lower())
    except Exception as exc:
        logger.warning("spaCy parsing failed, falling back to regex: %s", exc)
        return skills_db.find_matched_skills(text)

    # Build PhraseMatcher from all skill-related patterns
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

    patterns_added: set[str] = set()
    for skill in skills_db.all_skills:
        all_terms = [skill.name.lower()] + skill.aliases + skill.related_terms
        for term in all_terms:
            term_lower = term.lower().strip()
            if term_lower and term_lower not in patterns_added:
                patterns_added.add(term_lower)
                matcher.add(skill.name, [nlp.make_doc(term_lower)])

    matches = matcher(doc)

    result: dict[str, int] = {}
    for match_id, _start, _end in matches:
        skill_name = nlp.vocab.strings[match_id]
        result[skill_name] = result.get(skill_name, 0) + 1

    return result


# ---------------------------------------------------------------------------
# Scoring logic
# ---------------------------------------------------------------------------

def _compute_skill_score(
    matched_skills: dict[str, int],
    skills_db: SkillsDatabase,
) -> float:
    """
    Compute the skill score as the percentage of known skills found in the
    resume. Returns a value between 0 and 100.
    """
    total = len(skills_db.all_skills)
    if total == 0:
        return 0.0
    matched_count = len(matched_skills)
    return round((matched_count / total) * 100, 1)


def _compute_resume_strength(
    matched_skills: dict[str, int],
    sections: ResumeSections,
    skills_db: SkillsDatabase,
) -> float:
    """
    Compute an overall resume strength score (0–100).

    Weighting:
      - Skill coverage:     30 points (proportion of known skills matched)
      - Experience section: 20 points
      - Education section:  20 points
      - Projects section:   15 points
      - Skills section:     10 points
      - Content length:      5 points (bonus if resume has sufficient text)
    """
    score = 0.0

    # --- Skill coverage (30 points) ---
    total_skills = len(skills_db.all_skills)
    if total_skills > 0:
        matched_ratio = len(matched_skills) / total_skills
        score += matched_ratio * 30

    # --- Section presence (65 points) ---
    has_edu = bool(sections.education.strip())
    has_exp = bool(sections.experience.strip())
    has_proj = bool(sections.projects.strip())
    has_skill_sec = bool(sections.skills_section.strip())

    if has_edu:
        score += 20
    if has_exp:
        score += 20
    if has_proj:
        score += 15
    if has_skill_sec:
        score += 10

    # --- Content bonus (5 points) ---
    total_text = " ".join(filter(None, [
        sections.education,
        sections.experience,
        sections.projects,
        sections.skills_section,
        sections.other,
    ]))
    word_count = len(total_text.split())
    if word_count > 200:
        score += 5
    elif word_count > 100:
        score += 2

    return round(min(score, 100.0), 1)


# ---------------------------------------------------------------------------
# Strengths & weaknesses
# ---------------------------------------------------------------------------

def _generate_strengths(
    matched_skills: dict[str, int],
    sections: ResumeSections,
    skills_db: SkillsDatabase,
    skill_score: float,
    resume_strength: float,
) -> list[str]:
    """Generate a list of strengths based on analysis results."""
    strengths: list[str] = []

    # Strong skill coverage
    if skill_score >= 60:
        strengths.append(
            f"Strong skill coverage — {len(matched_skills)} out of "
            f"{len(skills_db.all_skills)} tracked skills detected."
        )
    elif skill_score >= 30:
        strengths.append(
            f"Moderate skill coverage with {len(matched_skills)} "
            f"tracked skills detected."
        )

    # Section presence
    if sections.experience.strip():
        words_exp = len(sections.experience.split())
        if words_exp > 50:
            strengths.append("Detailed work experience section with substantial content.")
        else:
            strengths.append("Work experience section present.")

    if sections.education.strip():
        strengths.append("Education background clearly listed.")

    if sections.projects.strip():
        strengths.append("Projects section present — shows practical application.")

    if sections.skills_section.strip():
        strengths.append("Dedicated skills section makes it easy to identify qualifications.")

    # Overall strength
    if resume_strength >= 70:
        strengths.append("Overall resume strength is strong.")

    if not strengths:
        strengths.append("Basic resume structure detected.")

    return strengths


def _generate_weaknesses(
    matched_skills: dict[str, int],
    missing_skills: list[str],
    sections: ResumeSections,
    skills_db: SkillsDatabase,
    skill_score: float,
    resume_strength: float,
) -> list[str]:
    """Generate a list of weaknesses / areas for improvement."""
    weaknesses: list[str] = []

    # Low skill coverage
    if skill_score < 30:
        weaknesses.append(
            f"Low skill coverage — only {len(matched_skills)} tracked "
            f"skill(s) detected out of {len(skills_db.all_skills)}."
        )
    elif skill_score < 60:
        weaknesses.append(
            f"Moderate skill coverage. Consider adding more of the "
            f"{len(missing_skills)} missing skills relevant to your target role."
        )

    # Missing sections
    if not sections.experience.strip():
        weaknesses.append("No work experience section found — critical for most roles.")

    if not sections.education.strip():
        weaknesses.append("No education section found — important for entry-level roles.")

    if not sections.projects.strip():
        weaknesses.append("No projects section found — practical examples strengthen a resume.")

    if not sections.skills_section.strip():
        weaknesses.append(
            "No dedicated skills section found — a skills summary helps ATS parsers."
        )

    # Overall strength
    if resume_strength < 40:
        weaknesses.append("Overall resume strength is low — consider restructuring.")

    if not weaknesses:
        weaknesses.append("No significant weaknesses detected.")

    return weaknesses


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

class ResumeAnalyzer:
    """
    Main entry point for resume analysis.

    Wraps spaCy initialisation, section extraction, skill matching, and
    scoring into a single call.
    """

    def __init__(self, skills_db: Optional[SkillsDatabase] = None) -> None:
        self.skills_db = skills_db or SkillsDatabase()
        self._nlp = _load_spacy_model()
        if self._nlp is None:
            logger.warning(
                "spaCy model unavailable — analysis will use regex-only matching."
            )

    def analyze(self, text: str) -> AnalysisResult:
        """
        Run the full analysis pipeline on a resume's extracted text.

        Args:
            text: The raw extracted text from a PDF resume.

        Returns:
            An AnalysisResult dataclass with all scores, matched skills,
            and qualitative feedback.
        """
        if not text:
            return AnalysisResult(
                weaknesses=["No text provided for analysis."],
            )

        # --- Step 1: Extract sections ---
        sections = _extract_sections(text)

        # --- Step 2: Match skills ---
        if self._nlp is not None:
            matched = _extract_skills_spacy(text, self._nlp, self.skills_db)
        else:
            matched = self.skills_db.find_matched_skills(text)

        # --- Step 3: Determine missing skills ---
        missing = self.skills_db.get_missing_skills(matched)

        # --- Step 4: Compute scores ---
        skill_score = _compute_skill_score(matched, self.skills_db)
        strength = _compute_resume_strength(matched, sections, self.skills_db)

        # --- Step 5: Qualitative feedback ---
        strengths = _generate_strengths(
            matched, sections, self.skills_db, skill_score, strength
        )
        weaknesses = _generate_weaknesses(
            matched, missing, sections, self.skills_db, skill_score, strength
        )

        return AnalysisResult(
            matched_skills=matched,
            skill_score=skill_score,
            resume_strength=strength,
            has_education=bool(sections.education.strip()),
            has_experience=bool(sections.experience.strip()),
            has_projects=bool(sections.projects.strip()),
            has_skills_section=bool(sections.skills_section.strip()),
            sections=sections,
            strengths=strengths,
            weaknesses=weaknesses,
            missing_skills_list=missing,
        )
