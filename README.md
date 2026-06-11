# 📄 AI Resume Analyzer

A production-ready AI-powered resume analysis tool built with **Python**, **Streamlit**, and **spaCy**.

Upload a PDF resume → Get NLP analysis → Compare against any job description. All local, no paid APIs.

---

## ✨ Features

- **PDF Upload & Text Extraction** — Upload any PDF resume; text is extracted with PyPDF2
- **NLP-Powered Analysis** — Uses spaCy + rule-based NLP to extract and evaluate resume sections
- **Skills Matching** — Matches your resume against a curated database of 12 essential skills
- **Section Extraction** — Automatically identifies Education, Experience, Projects, and Skills sections
- **Scoring** — Skill Score (0–100%) and Resume Strength (0–100)
- **Qualitative Feedback** — Actionable strengths and weaknesses tailored to your resume
- **JD Matching** — Paste a job description and get an instant match analysis (TF-IDF + cosine similarity)
- **ATS Score** — Blended metric (60% match + 40% keyword coverage)
- **Skill Gap Analysis** — Recommended skills based on missing JD keywords
- **Download** — Export extracted text as a `.txt` file

---

## 🗂️ Project Structure

```
ai-resume-analyzer/
├── frontend/
│   ├── __init__.py
│   └── app.py                 # Streamlit application with analysis and JD matching UI
├── backend/
│   ├── __init__.py
│   ├── extractor.py            # PDF text extraction (PyPDF2)
│   ├── skills_db.py            # Skills database loader & matcher
│   ├── analyzer.py             # Core NLP analysis engine (spaCy + rules)
│   └── jd_matcher.py           # JD-resume comparison (TF-IDF, cosine similarity)
├── utils/
│   ├── __init__.py
│   └── helpers.py              # Validation, cleaning, utility functions
├── data/
│   ├── .gitkeep
│   └── skills_database.json    # Structured skills database (12 skills)
├── tests/
│   ├── __init__.py
│   ├── test_extractor.py       # PDF extraction tests
│   ├── test_analyzer.py        # NLP analysis tests
│   ├── test_skills_db.py       # Skills database tests
│   ├── test_jd_matcher.py      # JD matching tests
│   └── test_helpers.py         # Utility function tests
├── scripts/
│   └── generate_sample_resume.py  # Generate a sample resume PDF for testing
├── .streamlit/
│   └── config.toml             # Streamlit theme configuration
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
cd ai-resume-analyzer
python3 -m venv venv
source venv/bin/activate                # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm  # Optional — auto-downloads on first run
```

### Run the App

```bash
streamlit run frontend/app.py
```

Opens at **`http://localhost:8501`**.

### Generate a Sample Resume (for testing)

```bash
python scripts/generate_sample_resume.py
```

This creates `data/sample_resume.pdf` — a realistic resume you can upload to test all features.

### Run Tests

```bash
pytest tests/ -v
```

76 tests covering extraction, analysis, skills matching, JD matching, and utilities.

---

## 🎯 Usage Flow

```
1. Upload PDF → 2. Extract Text → 3. Analyze Resume
                                      │
                                      ├── Skill Score (%)
                                      ├── Resume Strength (0-100)
                                      ├── Matched / Missing Skills
                                      ├── Strengths & Weaknesses
                                      └── Extracted Sections (tabs)
                                      
4. Paste Job Description → 5. Compare with JD
                             │
                             ├── Match % (cosine similarity)
                             ├── ATS Score (0-100)
                             ├── Keyword Coverage %
                             ├── Keyword Importance Chart (Altair)
                             ├── Matched / Missing Keywords
                             └── Recommended Skills to Learn
```

---

## 🧠 Skills Database

The analyzer tracks **12 skills** across **9 categories**:

| Category                     | Skills                                           |
|------------------------------|--------------------------------------------------|
| Programming Languages        | Python, Java, JavaScript                         |
| Databases                    | SQL                                              |
| Frontend                     | HTML, CSS                                        |
| Frontend Frameworks          | React                                            |
| Backend                      | Node.js                                          |
| Data Science & AI            | Machine Learning                                 |
| Computer Science Fundamentals| Data Structures and Algorithms                   |
| Dev Tools                    | Git                                              |
| DevOps & Cloud               | Docker                                           |

Extend by editing `data/skills_database.json`.

---

## 🧪 Scoring Methodology

### Resume Analysis (0–100)

| Criterion                  | Weight |
|----------------------------|--------|
| Skill coverage             | 30 pts |
| Experience section present | 20 pts |
| Education section present  | 20 pts |
| Projects section present   | 15 pts |
| Skills section present     | 10 pts |
| Content length bonus       |  5 pts |

### JD Matching

| Metric               | Description                                      |
|----------------------|--------------------------------------------------|
| **Match %**          | Cosine similarity between TF-IDF vectors (0–100) |
| **ATS Score**        | 60% × Match % + 40% × Keyword coverage (0–100)  |
| **Keyword Coverage** | % of top 30 JD keywords found in resume (0–100)  |

---

## 🛠️ Technology Stack

| Component           | Technology                             |
|---------------------|----------------------------------------|
| Frontend            | Streamlit + Altair charts              |
| PDF Engine          | PyPDF2                                 |
| NLP Engine          | spaCy (`en_core_web_sm`)               |
| ML / Vectorisation  | scikit-learn (TF-IDF, cosine similarity) |
| Data                | Pandas                                 |
| Testing             | Pytest                                 |
| Language            | Python 3.10+                           |

---

## 📄 License

MIT
