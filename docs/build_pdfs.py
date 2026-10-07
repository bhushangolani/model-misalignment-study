"""Render every Markdown write-up in docs/ to PDF. Styled by default; files ending in _plain.md get the plain look.
    python docs/build_pdfs.py
"""
import re
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, ListFlowable, ListItem

AUTHORS = "Bhushan Golani, Virum Ranka"

def build(md_path: Path, plain: bool):
    md = md_path.read_text().split("\n")
    title = next((l[2:] for l in md if l.startswith("# ")), md_path.stem)
    F, FB = ("Times-Roman", "Times-Bold") if plain else ("Helvetica", "Helvetica-Bold")
    hcol = colors.black if plain else colors.HexColor("#1a3d6d")
    doc = SimpleDocTemplate(str(md_path.with_suffix(".pdf")), pagesize=letter, leftMargin=0.85*inch, rightMargin=0.85*inch,
                            topMargin=0.7*inch, bottomMargin=0.7*inch, title=title, author=AUTHORS)
    H1 = ParagraphStyle("H1", fontName=FB, fontSize=16, leading=20, spaceAfter=6)
    H2 = ParagraphStyle("H2", fontName=FB, fontSize=12, leading=15, spaceBefore=9, spaceAfter=3, textColor=hcol)
    B = ParagraphStyle("B", fontName=F, fontSize=10.2 if plain else 9.8, leading=13.2, spaceAfter=4)
    Meta = ParagraphStyle("Meta", parent=B, spaceAfter=1.5); Li = ParagraphStyle("Li", parent=B, spaceAfter=2)
    Cell = ParagraphStyle("Cell", fontName=F, fontSize=9.4, leading=12); CellB = ParagraphStyle("CellB", parent=Cell, fontName=FB)
    W = 6.8*inch
    def inline(t):
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t); t = re.sub(r"\*(.+?)\*", r"<i>\1</i>", t)
        return re.sub(r"`(.+?)`", r"<font face='Courier' size='9.3'>\1</font>", t)
    def table(rows):
        header, body = rows[0], rows[2:]
        data = [[Paragraph(inline(c), CellB) for c in header]] + [[Paragraph(inline(c), Cell) for c in r] for r in body]
        n = len(header); t = Table(data, colWidths=[2.5*inch] + [(W-2.5*inch)/(n-1)]*(n-1), repeatRows=1)
        if plain:
            st = [("LINEABOVE",(0,0),(-1,0),0.8,colors.black),("LINEBELOW",(0,0),(-1,0),0.5,colors.black),("LINEBELOW",(0,-1),(-1,-1),0.8,colors.black)]
        else:
            st = [("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8eef7")),("GRID",(0,0),(-1,-1),0.4,colors.HexColor("#b8c4d6"))]
        t.setStyle(TableStyle(st + [("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),4),("RIGHTPADDING",(0,0),(-1,-1),4),("TOPPADDING",(0,0),(-1,-1),2.5),("BOTTOMPADDING",(0,0),(-1,-1),2.5)]))
        return t
    s, i = [], 0
    while i < len(md):
        line = md[i]
        if line.startswith("# "): s.append(Paragraph(inline(line[2:]), H1))
        elif line.startswith("## "): s.append(Paragraph(inline(line[3:]), H2))
        elif line.strip() == "---": s += [Spacer(1, 2), HRFlowable(width="100%", thickness=0.5, color=colors.black if plain else colors.HexColor("#999999")), Spacer(1, 2)]
        elif line.startswith("|"):
            rows = []
            while i < len(md) and md[i].startswith("|"): rows.append([c.strip() for c in md[i].strip().strip("|").split("|")]); i += 1
            s += [table(rows), Spacer(1, 5)]; continue
        elif re.match(r"^\d+\. ", line):
            items = []
            while i < len(md) and re.match(r"^\d+\. ", md[i]): items.append(re.sub(r"^\d+\. ", "", md[i])); i += 1
            s += [ListFlowable([ListItem(Paragraph(inline(t), Li), leftIndent=14) for t in items], bulletType="1", leftIndent=18, bulletFontName=F, bulletFontSize=10), Spacer(1, 2)]; continue
        elif line.startswith("**") and i < 6: s.append(Paragraph(inline(line), Meta))
        elif line.strip(): s.append(Paragraph(inline(line), B))
        i += 1
    doc.build(s)
    return md_path.with_suffix(".pdf")

if __name__ == "__main__":
    for md in sorted(Path(__file__).parent.glob("*.md")):
        print("built", build(md, plain=md.stem.endswith("_plain")))
