"""Build the fat PDF for the huge-PDF checkbox.

Run: python -m scripts.generate_huge_pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, PageBreak


OUT = ROOT / "data" / "fixtures" / "docs" / "globex_incident_postmortem.pdf"
MD = ROOT / "data" / "fixtures" / "docs" / "globex_incident_postmortem.md"


def build_pdf(path: Path = OUT, pages: int = 55) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    intro = MD.read_text(encoding="utf-8") if MD.exists() else "Globex BUG-123 postmortem"

    doc = SimpleDocTemplate(str(path), pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("Globex Incident Postmortem — BUG-123 Cascade", styles["Title"]))
    story.append(Spacer(1, 12))
    for line in intro.splitlines():
        safe = (
            line.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        if not safe.strip():
            story.append(Spacer(1, 6))
            continue
        style = styles["Heading2"] if safe.startswith("#") else styles["BodyText"]
        story.append(Paragraph(safe.lstrip("# "), style))
        story.append(Spacer(1, 4))

    # pad until ~55 pages — need a real "huge PDF" for the form
    for i in range(1, pages):
        story.append(PageBreak())
        story.append(Paragraph(f"Appendix page {i + 1} — BUG-123 / Globex / Priya Sharma", styles["Heading1"]))
        story.append(Spacer(1, 8))
        for block in range(28):
            story.append(
                Paragraph(
                    f"Technical note {block + 1}: webhook idempotency for Globex checkout "
                    f"(BUG-123). Owner Priya Sharma. Revenue at risk $50,000 (Attio). "
                    f"Slack #incidents coordinates payments.v2_webhook. Gmail thread with "
                    f"Jordan Lee remains open. Marcus Wei filed the Linear ticket on project "
                    f"Payments Reliability. Riley Park owns the Negotiation-stage expansion deal. "
                    f"Sam Okonkwo owns the feature flag rollout. Page bulk block {i}-{block}. "
                    + ("Additional soak-test checklist item. " * 8),
                    styles["BodyText"],
                )
            )
            story.append(Spacer(1, 4))

    doc.build(story)
    size_mb = path.stat().st_size / (1024 * 1024)
    print(f"Wrote {path} ({size_mb:.2f} MB, target pages={pages})")
    return path


if __name__ == "__main__":
    build_pdf()
