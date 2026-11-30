"""Download the negotiation email the user edited, as DOCX or PDF.

Formatting only: the text arrives in the request, is rendered in memory, streamed back, and never stored or logged.
"""

from __future__ import annotations

import io

from docx import Document
from fastapi import APIRouter
from fastapi.responses import Response
from fpdf import FPDF
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/export")

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
_LATIN1_FIXES = {"—": "-", "–": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "≈": "~", "−": "-", "…": "...", " ": " "}


class EmailDoc(BaseModel):
    """The email as the user edited it."""

    subject: str = Field("", max_length=300)
    body: str = Field("", max_length=10_000)


def _latin1(text: str) -> str:
    """PDF core fonts are Latin-1: swap typographic characters, drop anything else unprintable."""
    for a, b in _LATIN1_FIXES.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


@router.post("/email.docx")
async def email_docx(doc: EmailDoc) -> Response:
    """The email as a Word document."""
    d = Document()
    d.add_heading(doc.subject or "Negotiation email", level=2)
    for para in doc.body.split("\n\n"):
        d.add_paragraph(para)
    buf = io.BytesIO()
    d.save(buf)
    return Response(
        buf.getvalue(),
        media_type=DOCX_TYPE,
        headers={"Content-Disposition": 'attachment; filename="negotiation-email.docx"'},
    )


@router.post("/email.pdf")
async def email_pdf(doc: EmailDoc) -> Response:
    """The email as a one-page PDF."""
    pdf = FPDF(format="Letter")
    pdf.set_margins(22, 22, 22)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.multi_cell(0, 7, _latin1(f"Subject: {doc.subject}"))
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, _latin1(doc.body))
    return Response(
        bytes(pdf.output()),
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="negotiation-email.pdf"'},
    )
