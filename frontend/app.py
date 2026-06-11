"""
AI Resume Analyzer — Streamlit Frontend

Provides the user interface for:
- Uploading PDF resumes
- Extracting and displaying text content
- Running NLP-based analysis (skills, education, experience, projects)
- Viewing scores, strengths, weaknesses, and detailed breakdowns
"""

import logging
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from backend.extractor import (
    PDFExtractionError,
    extract_text_from_upload,
)
from backend.analyzer import ResumeAnalyzer, AnalysisResult
from backend.jd_matcher import JDMatchResult, match_resume_to_jd
from backend.skills_db import SkillsDatabase
from utils.helpers import (
    clean_text,
    count_words,
    format_file_size,
    setup_logging,
    validate_uploaded_file,
)

# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
setup_logging()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _score_color(value: float, thresholds: tuple[float, float] = (70, 40)) -> str:
    """Return a colour hex based on score thresholds."""
    if value >= thresholds[0]:
        return "#2ECC71"  # green
    if value >= thresholds[1]:
        return "#F1C40F"  # amber
    return "#E74C3C"      # red


def _render_score_card(
    label: str,
    value: str,
    subtitle: str,
    color: str,
    compact: bool = False,
) -> None:
    """Render a styled score card using inline HTML."""
    v_pad = "1.2rem" if compact else "1.5rem"
    v_font = "2.2rem" if compact else "3rem"
    s_font = "0.75rem" if compact else "0.9rem"
    l_font = "0.8rem" if compact else "0.9rem"

    st.markdown(
        f"""
        <div style="
            background: #f8f9fa;
            border-radius: 12px;
            padding: {v_pad};
            text-align: center;
            border: 2px solid {color};
        ">
            <p style="margin:0; font-size:{l_font}; color:#888;">{label}</p>
            <p style="margin:0; font-size:{v_font}; font-weight:700; color:{color};">
                {value}
            </p>
            <p style="margin:0; font-size:{s_font}; color:#888;">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Helpers: session state initialisation
# ---------------------------------------------------------------------------
def _init_session_state() -> None:
    """Initialise Streamlit session state variables."""
    defaults = {
        "extracted_text": "",
        "file_name": "",
        "file_size": 0,
        "analysis_result": None,
        "jd_text": "",
        "jd_match_result": None,
    }
    for key, default in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = default


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def _render_sidebar() -> None:
    """Render the sidebar with instructions and skill legend."""
    with st.sidebar:
        st.markdown("### 📋 Instructions")
        st.markdown(
            """
            1. Click **Browse files** to upload a PDF resume.
            2. Click **Extract Text** to start processing.
            3. Click **Analyze Resume** to run NLP analysis.
            4. Paste a **Job Description** and click **Compare with JD**.

            ---

            **Supported format:** PDF  
            **Max file size:** 10 MB

            ---
            """
        )

        st.markdown("### 🧠 Skills Tracked")
        db = _get_skills_db()
        for cat in db.categories:
            skills_in_cat = db.get_skills_by_category(cat)
            labels = " · ".join(s.name for s in skills_in_cat)
            st.markdown(f"**{cat}**  \n{labels}")

        st.markdown("---")
        st.caption("Built with Streamlit · PyPDF2 · spaCy")


# ---------------------------------------------------------------------------
# UI — Header
# ---------------------------------------------------------------------------
def _render_header() -> None:
    """Render the application header."""
    st.markdown(
        """
        <h1 style="text-align: center; color: #1E88E5;">
            📄 AI Resume Analyzer
        </h1>
        <p style="text-align: center; color: #555; font-size: 1.1rem;">
            Upload your resume (PDF) to extract text and get an instant
            NLP-powered analysis.
        </p>
        <hr style="margin: 1rem 0;">
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# UI — File uploader & extraction
# ---------------------------------------------------------------------------
def _render_uploader() -> None:
    """Render the file upload widget and extraction controls."""
    uploaded_file = st.file_uploader(
        "Choose a PDF resume",
        type=["pdf"],
        label_visibility="collapsed",
    )

    if uploaded_file is None:
        # Reset state when file is removed
        st.session_state.extracted_text = ""
        st.session_state.file_name = ""
        st.session_state.file_size = 0
        st.session_state.analysis_result = None
        return

    # Validate the uploaded file
    error = validate_uploaded_file(uploaded_file, max_size=MAX_FILE_SIZE)
    if error:
        st.error(f"⚠️ {error}")
        return

    # Display file info
    col1, col2 = st.columns(2)
    with col1:
        st.info(f"**File:** {uploaded_file.name}")
    with col2:
        size = uploaded_file.size or 0
        st.info(f"**Size:** {format_file_size(size)}")

    # Extract text
    extract_col, analyze_col = st.columns([1, 1])
    with extract_col:
        if st.button("🔍 Extract Text", type="secondary", use_container_width=True):
            with st.spinner("Extracting text from PDF..."):
                try:
                    text = extract_text_from_upload(uploaded_file)
                    cleaned = clean_text(text)
                    st.session_state.extracted_text = cleaned
                    st.session_state.file_name = uploaded_file.name or ""
                    st.session_state.file_size = uploaded_file.size or 0
                    st.session_state.analysis_result = None
                    st.success("✅ Text extracted successfully!")
                    logger.info(
                        "Extracted %d words from '%s'",
                        count_words(cleaned),
                        uploaded_file.name,
                    )
                except PDFExtractionError as exc:
                    st.error(f"❌ {exc}")
                    logger.error("PDF extraction failed: %s", exc)
                except Exception as exc:
                    st.error(f"❌ An unexpected error occurred: {exc}")
                    logger.exception("Unexpected error during extraction.")

    # Analyze button (only when text is available)
    with analyze_col:
        if st.session_state.extracted_text:
            if st.button("🧠 Analyze Resume", type="primary", use_container_width=True):
                with st.spinner("Running NLP analysis... (first run downloads spaCy model)"):
                    try:
                        db_cached = _get_skills_db()
                        analyzer = _get_analyzer(db_cached)
                        result = analyzer.analyze(st.session_state.extracted_text)
                        st.session_state.analysis_result = result
                        st.success("✅ Analysis complete!")
                        logger.info(
                            "Analysis: skill_score=%.1f, strength=%.1f",
                            result.skill_score,
                            result.resume_strength,
                        )
                    except Exception as exc:
                        st.error(f"❌ Analysis failed: {exc}")
                        logger.exception("Analysis error.")


# ---------------------------------------------------------------------------
# UI — Extract text preview
# ---------------------------------------------------------------------------
def _render_text_preview() -> None:
    """Display the raw extracted text."""
    text = st.session_state.extracted_text
    if not text:
        return

    word_count = count_words(text)
    char_count = len(text)

    # Statistics row
    st.markdown("### 📊 Document Statistics")
    metric_cols = st.columns(4)
    with metric_cols[0]:
        st.metric("Words", f"{word_count:,}")
    with metric_cols[1]:
        st.metric("Characters", f"{char_count:,}")
    with metric_cols[2]:
        st.metric("Avg Word Length", f"{char_count / max(word_count, 1):.1f}")
    with metric_cols[3]:
        st.metric("Lines", f"{text.count(chr(10)) + 1:,}")

    # Extracted text preview
    with st.expander("📝 View Extracted Text", expanded=False):
        st.text_area(
            label="Resume content",
            value=text,
            height=350,
            label_visibility="collapsed",
        )

        st.download_button(
            label="💾 Download as TXT",
            data=text,
            file_name=f"{Path(st.session_state.file_name).stem}.txt",
            mime="text/plain",
            use_container_width=True,
        )


# ---------------------------------------------------------------------------
# UI — Analysis results
# ---------------------------------------------------------------------------
def _render_analysis() -> None:
    """Render the full NLP analysis results."""
    result: AnalysisResult | None = st.session_state.analysis_result
    if result is None:
        return

    st.markdown("---")
    st.markdown("## 🔬 Analysis Results")

    # ── Score cards ──────────────────────────────────────────────────────
    score_col1, score_col2 = st.columns(2)

    with score_col1:
        strength = result.resume_strength
        color = _score_color(strength)
        icon = "🟢" if strength >= 70 else ("🟡" if strength >= 40 else "🔴")
        _render_score_card(f"{icon} RESUME STRENGTH", f"{strength:.0f}", "/ 100", color)

    with score_col2:
        skill_score = result.skill_score
        color = _score_color(skill_score, (60, 30))
        _render_score_card(
            "🧠 SKILL SCORE", f"{skill_score:.0f}%",
            f"{result.matched_skills_count} / 12 skills matched", color,
        )

    # ── Section presence indicators ──────────────────────────────────────
    sections = result.sections
    sec_cols = st.columns(4)
    section_checks = [
        ("🎓 Education", result.has_education),
        ("💼 Experience", result.has_experience),
        ("🛠️ Projects", result.has_projects),
        ("📋 Skills", result.has_skills_section),
    ]
    for col, (label, present) in zip(sec_cols, section_checks):
        with col:
            mark = "✅" if present else "❌"
            st.markdown(f"**{mark} {label}**")

    # ── Matched Skills ───────────────────────────────────────────────────
    st.markdown("### ✅ Matched Skills")
    if result.matched_skills:
        # Sort by count descending
        sorted_skills = sorted(
            result.matched_skills.items(), key=lambda x: x[1], reverse=True
        )
        for skill_name, count in sorted_skills:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{skill_name}**")
            with col2:
                st.markdown(f"`{count} mention(s)`")
    else:
        st.info("No tracked skills detected in the resume.")

    # ── Missing Skills ───────────────────────────────────────────────────
    st.markdown("### ⬜ Missing Skills")
    if result.missing_skills_list:
        missing_cols = st.columns(3)
        for i, skill_name in enumerate(result.missing_skills_list):
            with missing_cols[i % 3]:
                st.markdown(f"- {skill_name}")
    else:
        st.success("All tracked skills are present!")

    # ── Strengths ────────────────────────────────────────────────────────
    st.markdown("### 💪 Strengths")
    for s in result.strengths:
        st.markdown(f"✅ {s}")

    # ── Weaknesses ───────────────────────────────────────────────────────
    st.markdown("### ⚠️ Areas for Improvement")
    for w in result.weaknesses:
        st.markdown(f"🔸 {w}")

    # ── Extracted Sections ───────────────────────────────────────────────
    st.markdown("### 📂 Extracted Sections")
    section_tabs = st.tabs(["Education", "Experience", "Projects", "Skills"])

    section_contents = [
        sections.education,
        sections.experience,
        sections.projects,
        sections.skills_section,
    ]

    for tab, content in zip(section_tabs, section_contents):
        with tab:
            if content.strip():
                st.text_area(
                    label="Section content",
                    value=content.strip(),
                    height=200,
                    label_visibility="collapsed",
                )
            else:
                st.info("Section not detected.")


# ---------------------------------------------------------------------------
# UI — Job Description matcher
# ---------------------------------------------------------------------------

def _render_jd_matcher() -> None:
    """Render the job description input and comparison controls."""
    if not st.session_state.extracted_text:
        return

    st.markdown("---")
    st.markdown("## 🎯 Job Description Match")
    st.markdown(
        "Paste a job description below to compare against your resume. "
        "The analysis uses TF-IDF keyword matching and cosine similarity."
    )

    jd_text = st.text_area(
        "Paste Job Description",
        value=st.session_state.jd_text,
        height=250,
        placeholder="Paste the full job description here...",
        label_visibility="collapsed",
        key="jd_text_input",
    )

    # Sync session state
    st.session_state.jd_text = jd_text

    compare_col, _ = st.columns([1, 3])
    with compare_col:
        if st.button(
            "📊 Compare with JD",
            type="primary",
            use_container_width=True,
            disabled=not jd_text.strip(),
        ):
            with st.spinner("Computing match scores..."):
                try:
                    db = _get_skills_db()
                    result = match_resume_to_jd(
                        resume_text=st.session_state.extracted_text,
                        jd_text=jd_text,
                        skills_db=db,
                    )
                    st.session_state.jd_match_result = result
                    st.success("✅ Comparison complete!")
                    logger.info(
                        "JD match: match_pct=%.1f, ats=%.1f, matched=%d, missing=%d",
                        result.match_percentage,
                        result.ats_compatibility,
                        len(result.matched_keywords),
                        len(result.missing_keywords),
                    )
                except Exception as exc:
                    st.error(f"❌ Comparison failed: {exc}")
                    logger.exception("JD matching error.")


# ---------------------------------------------------------------------------
# UI — JD match results
# ---------------------------------------------------------------------------

def _render_jd_results() -> None:
    """Render the job description match results with charts."""
    result: JDMatchResult | None = st.session_state.jd_match_result
    if result is None:
        return

    # ── Score cards ──────────────────────────────────────────────────────
    st.markdown("### 📊 Match Scores")
    score_cols = st.columns(3)

    with score_cols[0]:
        match_pct = result.match_percentage
        color = _score_color(match_pct)
        _render_score_card("📊 MATCH", f"{match_pct:.0f}%", "Cosine Similarity", color, compact=True)

    with score_cols[1]:
        ats = result.ats_compatibility
        color = _score_color(ats)
        icon = "🟢" if ats >= 70 else ("🟡" if ats >= 40 else "🔴")
        _render_score_card(f"{icon} ATS SCORE", f"{ats:.0f}", "/ 100", color, compact=True)

    with score_cols[2]:
        kw_cov = result.keyword_coverage
        color = _score_color(kw_cov, (60, 30))
        total = len(result.matched_keywords) + len(result.missing_keywords)
        _render_score_card(
            "🔑 KEYWORD COVERAGE", f"{kw_cov:.0f}%",
            f"{len(result.matched_keywords)} / {total} matched", color, compact=True,
        )

    # ── Keyword importance chart ─────────────────────────────────────────
    if result.chart_data and len(result.chart_data["keyword"]) > 0:
        st.markdown("### 📈 Keyword Importance (Top JD Terms)")
        chart_df = result.chart_data
        # Build a colour-coded bar chart
        chart_data_for_plot = {
            "Keyword": chart_df["keyword"],
            "Importance (TF-IDF)": [
                v * 100 for v in chart_df["importance"]
            ],
            "Status": chart_df["status"],
        }
        df = pd.DataFrame(chart_data_for_plot)

        color_scale = alt.Scale(
            domain=["Matched", "Missing"],
            range=["#2ECC71", "#E74C3C"],
        )

        bars = (
            alt.Chart(df)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, size=18)
            .encode(
                x=alt.X("Importance (TF-IDF):Q", title="Importance"),
                y=alt.Y("Keyword:N", sort="-x", title=""),
                color=alt.Color(
                    "Status:N",
                    scale=color_scale,
                    legend=alt.Legend(title="Match Status"),
                ),
                tooltip=["Keyword", "Importance (TF-IDF)", "Status"],
            )
            .properties(height=min(40 * len(df), 500))
            .interactive()
        )
        st.altair_chart(bars, use_container_width=True)

    # ── Matched keywords ────────────────────────────────────────────────
    kw_col1, kw_col2 = st.columns(2)

    with kw_col1:
        st.markdown("### ✅ Matched Keywords")
        if result.matched_keywords:
            # Show as tags
            tags_html = "".join(
                f'<span style="'
                f'display:inline-block;'
                f'background:#E8F5E9;'
                f'color:#2E7D32;'
                f'padding:4px 10px;'
                f'margin:3px;'
                f'border-radius:12px;'
                f'font-size:0.85rem;'
                f'border:1px solid #A5D6A7;'
                f'">{kw}</span>'
                for kw in result.matched_keywords
            )
            st.markdown(
                f'<div style="line-height:2;">{tags_html}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.info("No keywords matched.")

    with kw_col2:
        st.markdown("### ❌ Missing Keywords")
        if result.missing_keywords:
            tags_html = "".join(
                f'<span style="'
                f'display:inline-block;'
                f'background:#FFEBEE;'
                f'color:#C62828;'
                f'padding:4px 10px;'
                f'margin:3px;'
                f'border-radius:12px;'
                f'font-size:0.85rem;'
                f'border:1px solid #EF9A9A;'
                f'">{kw}</span>'
                for kw in result.missing_keywords
            )
            st.markdown(
                f'<div style="line-height:2;">{tags_html}</div>',
                unsafe_allow_html=True,
            )
        else:
            st.success("All JD keywords are covered!")

    # ── Recommended skills ──────────────────────────────────────────────
    if result.recommended_skills:
        st.markdown("### 📚 Recommended Skills to Learn")
        st.markdown(
            "Based on the missing keywords, consider learning or highlighting "
            "these skills:"
        )
        rec_cols = st.columns(3)
        for i, skill in enumerate(result.recommended_skills):
            with rec_cols[i % 3]:
                st.markdown(
                    f'<span style="'
                    f'display:inline-block;'
                    f'background:#FFF3E0;'
                    f'color:#E65100;'
                    f'padding:6px 14px;'
                    f'margin:4px;'
                    f'border-radius:8px;'
                    f'font-size:0.9rem;'
                    f'font-weight:600;'
                    f'border:1px solid #FFCC80;'
                    f'">📖 {skill}</span>',
                    unsafe_allow_html=True,
                )


# ---------------------------------------------------------------------------
# Cached resources (Streamlit — survives re-runs)
# ---------------------------------------------------------------------------

@st.cache_resource
def _get_skills_db() -> SkillsDatabase:
    """Return a cached SkillsDatabase instance."""
    return SkillsDatabase()


@st.cache_resource
def _get_analyzer(_db: SkillsDatabase) -> ResumeAnalyzer:
    """
    Return a cached ResumeAnalyzer instance.

    The leading underscore prevents Streamlit from hashing the argument
    for display; only the object identity matters for cache invalidation.
    """
    return ResumeAnalyzer(skills_db=_db)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def main() -> None:
    """Main application entry point."""
    _init_session_state()
    _render_sidebar()
    _render_header()
    _render_uploader()
    _render_text_preview()
    _render_analysis()
    _render_jd_matcher()
    _render_jd_results()


if __name__ == "__main__":
    main()
