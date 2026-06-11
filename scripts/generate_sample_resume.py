#!/usr/bin/env python3
"""
Generate a sample resume PDF for testing the AI Resume Analyzer.

Usage:
    python scripts/generate_sample_resume.py

Requires:
    pip install fpdf2
"""

from pathlib import Path

from fpdf import FPDF


class SampleResume(FPDF):
    """A simple PDF resume generator for testing."""

    def header(self) -> None:
        """Suppress default page headers."""
        pass

    def _header_block(self, text: str) -> None:
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(30, 136, 229)  # Blue accent
        self.cell(0, 10, text, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(30, 136, 229)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)

    def _bullet(self, text: str) -> None:
        self.set_font("Helvetica", "", 11)
        self.set_text_color(60, 60, 60)
        self.cell(5)
        self.cell(0, 7, f"- {text}", new_x="LMARGIN", new_y="NEXT")

    def build(self):
        self.add_page()
        self.set_auto_page_break(auto=True, margin=20)

        # ── Name & Title ─────────────────────────────────────────────
        self.set_font("Helvetica", "B", 26)
        self.set_text_color(26, 26, 46)
        self.cell(0, 14, "Alex Johnson", new_x="LMARGIN", new_y="NEXT", align="C")
        self.set_font("Helvetica", "", 12)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "Software Engineer | Full-Stack Developer", new_x="LMARGIN", new_y="NEXT", align="C")
        self.cell(0, 6, "alex.johnson@email.com | (555) 123-4567 | github.com/alexj", new_x="LMARGIN", new_y="NEXT", align="C")
        self.ln(6)

        # ── Summary ──────────────────────────────────────────────────
        self._header_block("SUMMARY")
        self.set_font("Helvetica", "", 11)
        self.set_text_color(60, 60, 60)
        self.multi_cell(0, 6,
            "Software engineer with 4+ years of experience building full-stack web "
            "applications. Proficient in Python, JavaScript, React, and cloud deployment. "
            "Passionate about clean code, system design, and mentoring junior developers."
        )
        self.ln(4)

        # ── Skills ───────────────────────────────────────────────────
        self._header_block("SKILLS")
        self.set_font("Helvetica", "", 11)
        self.set_text_color(60, 60, 60)
        skills_text = (
            "Languages: Python, JavaScript, Java, SQL\n"
            "Frontend: React, HTML, CSS, Tailwind\n"
            "Backend: Node.js, Django, FastAPI\n"
            "DevOps: Docker, Git, AWS, CI/CD\n"
            "Other: Machine Learning, Data Structures & Algorithms"
        )
        self.multi_cell(0, 6, skills_text)
        self.ln(4)

        # ── Experience ───────────────────────────────────────────────
        self._header_block("EXPERIENCE")

        self.set_font("Helvetica", "B", 12)
        self.set_text_color(26, 26, 46)
        self.cell(0, 8, "Senior Software Engineer", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, "TechCorp Inc. | Jan 2022 - Present", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(60, 60, 60)
        self.set_font("Helvetica", "", 11)
        self._bullet("Led a team of 5 developers building a React-based dashboard serving 50K+ users")
        self._bullet("Designed and deployed REST APIs using Python (FastAPI) and PostgreSQL")
        self._bullet("Containerized microservices with Docker and orchestrated with Kubernetes")
        self._bullet("Reduced deployment time by 60% through CI/CD pipeline automation (GitHub Actions)")
        self.ln(3)

        self.set_font("Helvetica", "B", 12)
        self.set_text_color(26, 26, 46)
        self.cell(0, 8, "Software Developer", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, "StartupXYZ | Jun 2019 - Dec 2021", new_x="LMARGIN", new_y="NEXT")
        self.set_text_color(60, 60, 60)
        self.set_font("Helvetica", "", 11)
        self._bullet("Built and maintained full-stack features using React, Node.js, and MongoDB")
        self._bullet("Implemented SQL database optimizations that improved query performance by 40%")
        self._bullet("Wrote unit tests with Jest and Pytest, achieving 90% code coverage")
        self.ln(4)

        # ── Projects ─────────────────────────────────────────────────
        self._header_block("PROJECTS")

        self.set_font("Helvetica", "B", 12)
        self.set_text_color(26, 26, 46)
        self.cell(0, 8, "Open Source Contribution: Analytics Dashboard", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 11)
        self.set_text_color(60, 60, 60)
        self._bullet("Built a real-time analytics dashboard using React, D3.js, and WebSockets")
        self._bullet("1,200+ GitHub stars, 40+ contributors")

        self.ln(3)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(26, 26, 46)
        self.cell(0, 8, "ML Model Deployment Pipeline", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 11)
        self.set_text_color(60, 60, 60)
        self._bullet("Developed end-to-end ML pipeline using scikit-learn and Flask")
        self._bullet("Deployed on AWS EC2 with Docker, serving 10K+ predictions/day")
        self.ln(4)

        # ── Education ────────────────────────────────────────────────
        self._header_block("EDUCATION")
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(26, 26, 46)
        self.cell(0, 8, "B.Tech in Computer Science", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 6, "State University | 2015 - 2019 | GPA: 3.8/4.0", new_x="LMARGIN", new_y="NEXT")

        return self.output()


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "sample_resume.pdf"

    pdf = SampleResume()
    pdf_bytes = pdf.build()
    out_path.write_bytes(pdf_bytes)
    print(f"✅ Sample resume generated: {out_path}")
    print(f"   Size: {len(pdf_bytes) / 1024:.1f} KB")
    print(f"   Pages: {pdf.pages_count}")


if __name__ == "__main__":
    main()
