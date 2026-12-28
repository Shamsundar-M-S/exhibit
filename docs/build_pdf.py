"""Make docs/design.pdf from docs/design.md, or a PDF beside any other Markdown file named. Needs reportlab.
Run: python docs/build_pdf.py [file.md]"""
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle as Style
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, Preformatted, SimpleDocTemplate, Table, TableStyle

HERE = Path(__file__).parent
WIDTH = A4[0] - 36 * mm
BODY = Style("body", fontName="Times-Roman", fontSize=9.6, leading=11.9, spaceAfter=4.5)
CELL = Style("cell", parent=BODY, fontSize=8.7, leading=10.3, spaceAfter=0)
BULLET = Style("bullet", parent=BODY, leftIndent=11, bulletIndent=2, spaceAfter=2)
H1 = Style("h1", fontName="Times-Bold", fontSize=17, leading=21, spaceAfter=3)
H2 = Style("h2", fontName="Times-Bold", fontSize=11.8, leading=14, spaceBefore=6, spaceAfter=3)
CODE = Style("code", fontName="Courier", fontSize=7.5, leading=8.8, spaceAfter=5)


def inline(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"`([^`]+)`", r'<font face="Courier" size="8.3">\1</font>', t)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


def table(rows: list[str]) -> Table:
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows if not re.fullmatch(r"[|\-\s:]+", r)]
    size = [max(len(r[i]) for r in cells) ** 0.62 for i in range(len(cells[0]))]
    data = [[Paragraph(inline(c) if n else f"<b>{inline(c)}</b>", CELL) for c in r] for n, r in enumerate(cells)]
    t = Table(data, colWidths=[WIDTH * s / sum(size) for s in size], repeatRows=1, spaceBefore=1, spaceAfter=6)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black), ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.black),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1.8), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]))
    return t


def build(source: Path = HERE / "design.md") -> None:
    lines, out, i = source.read_text("utf-8").splitlines(), [], 0
    while i < len(lines):
        l = lines[i]
        i += 1
        if l.startswith("```"):
            j = lines.index("```", i)
            out.append(Preformatted("\n".join(lines[i:j]), CODE))
            i = j + 1
        elif l.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append(table(lines[i - 1:j]))
            i = j
        elif l.startswith("#"):
            out.append(Paragraph(inline(l.lstrip("# ")), H1 if l.startswith("# ") else H2))
        elif l.startswith("- "):
            out.append(Paragraph(inline(l[2:]), BULLET, bulletText="\u2022"))
        elif m := re.match(r"(\d+\.) (.+)", l):
            out.append(Paragraph(inline(m.group(2)), Style("step", parent=BULLET, leftIndent=16), bulletText=m.group(1)))
        elif l.strip():
            out.append(Paragraph(inline(l), BODY))
    story, k = [], 0
    while k < len(out):  # a heading stays with what follows it
        if getattr(out[k], "style", None) is H2:
            story.append(KeepTogether(out[k:k + 2]))
            k += 2
        else:
            story.append(KeepTogether(out[k]) if isinstance(out[k], Table) else out[k])
            k += 1

    def footer(c, d):
        c.setFont("Times-Roman", 8.5)
        c.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Page {d.page}")
    doc = SimpleDocTemplate(str(source.with_suffix(".pdf")), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=14 * mm, bottomMargin=15 * mm,
                            title=lines[0].lstrip("# "), author="Team MindMatrix", invariant=1)
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"{source.stem}.pdf, {doc.page} pages")


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:2]))
