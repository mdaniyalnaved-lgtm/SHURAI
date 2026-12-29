from __future__ import annotations
from pathlib import Path
import csv, io, json, os, zipfile
from .policy import scoped, Denied

FORMATS={".txt",".md",".csv",".json",".docx",".xlsx",".pptx",".pdf",".py",".js",".ts",".html",".css",".c",".cpp",".sql"}

def cells(text):
    rows=list(csv.reader(io.StringIO(text)))
    if not rows or len(rows)>300 or max(map(len,rows))>30: raise ValueError("CSV: 1–300 rows and at most 30 columns.")
    if any(c.lstrip().startswith(("=","+","-","@","\t","\r")) for row in rows for c in row):
        # Permit literal signed numeric values, block formula injection.
        for row in rows:
            for c in row:
                if c.lstrip().startswith(("=","+","-","@","\t","\r")):
                    try: float(c)
                    except ValueError: raise Denied("Spreadsheet formula-like cells are blocked; use literal data.")
    return rows

def generate(path,body):
    ext=path.suffix.lower()
    if ext not in FORMATS: raise Denied("Unsupported output format; executable formats are not allowed.")
    if len(body)>24000: raise ValueError("Content limit: 24,000 characters.")
    if ext in {".txt",".md",".py",".js",".ts",".html",".css",".c",".cpp",".sql"}:return body.encode("utf-8")
    if ext==".json":
        return json.dumps(json.loads(body),ensure_ascii=False,indent=2).encode("utf-8")
    if ext==".csv":
        buf=io.StringIO(); csv.writer(buf).writerows(cells(body));return buf.getvalue().encode("utf-8-sig")
    buf=io.BytesIO()
    if ext==".docx":
        from docx import Document
        d=Document()
        for line in body.splitlines():
            if line.startswith("# "): d.add_heading(line[2:],0)
            elif line.startswith("## "): d.add_heading(line[3:],1)
            elif line.startswith("- "): d.add_paragraph(line[2:],style="List Bullet")
            else: d.add_paragraph(line)
        d.save(buf)
        Document(io.BytesIO(buf.getvalue()))
    elif ext==".xlsx":
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter
        wb=Workbook(); ws=wb.active; ws.title="Data"
        for row in cells(body):
            def literal(s):
                try:return int(s)
                except ValueError:
                    try:
                        n=float(s)
                        return n if n==n and abs(n)!=float("inf") else s
                    except ValueError:return s
            ws.append([literal(c) for c in row])
        for c in ws[1]:
            c.font=Font(bold=True,color="FFFFFF");c.fill=PatternFill("solid",fgColor="163D50")
        ws.freeze_panes="A2"
        for i,col in enumerate(ws.columns,1):
            ws.column_dimensions[get_column_letter(i)].width=min(45,max(12,max(len(str(c.value or "")) for c in col)+3))
        wb.save(buf)
        load_workbook(io.BytesIO(buf.getvalue()),read_only=True).close()
    elif ext==".pptx":
        from pptx import Presentation
        from pptx.util import Inches, Pt
        from pptx.dml.color import RGBColor
        deck=Presentation(); deck.slide_width=Inches(13.333);deck.slide_height=Inches(7.5)
        blocks=body.split("\n---\n")
        if len(blocks)>20: raise ValueError("At most 20 slides.")
        for block in blocks:
            lines=[s.strip() for s in block.splitlines() if s.strip()]
            if not lines: continue
            if len(lines[0])>90 or len(lines)>7 or any(len(x)>110 for x in lines[1:]):raise ValueError("Each slide: title <=90 characters, up to 6 short body lines.")
            s=deck.slides.add_slide(deck.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=RGBColor.from_string("0B1725")
            title=s.shapes.add_textbox(Inches(.65), Inches(.6), Inches(12), Inches(1.5)).text_frame
            title.word_wrap=True;p=title.paragraphs[0];p.text=lines[0].lstrip("# ");p.font.size=Pt(34);p.font.bold=True;p.font.color.rgb=RGBColor.from_string("6CE7DD")
            tf=s.shapes.add_textbox(Inches(.8), Inches(2.3), Inches(11.7), Inches(4.7)).text_frame;tf.word_wrap=True
            for i,line in enumerate(lines[1:]):
                p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line.lstrip("- ");p.font.size=Pt(23);p.font.color.rgb=RGBColor.from_string("E9F1F5");p.space_after=Pt(12)
        if not len(deck.slides): raise ValueError("No slide content.")
        deck.save(buf);Presentation(io.BytesIO(buf.getvalue()))
    elif ext==".pdf":
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from xml.sax.saxutils import escape
        from pypdf import PdfReader
        styles=getSampleStyleSheet(); content=[]
        for line in body.splitlines():
            content.extend([Paragraph(escape(line.lstrip("# ")) or " ",styles["Heading1" if line.startswith("# ") else "BodyText"]),Spacer(1,8)])
        if not content: content.append(Paragraph(" ",styles["BodyText"]))
        SimpleDocTemplate(buf).build(content)
        if not len(PdfReader(io.BytesIO(buf.getvalue())).pages):raise RuntimeError("Empty PDF.")
    return buf.getvalue()

def create(root,relative,body):
    p=scoped(root,relative,exists=False)
    if p.exists() or not p.parent.is_dir():raise Denied("Choose a new filename in an existing folder.")
    content=generate(p,body)
    p=scoped(root,relative,exists=False)
    with p.open("xb") as f: f.write(content)
    if p.stat().st_size!=len(content):raise RuntimeError("Write verification failed.")
    return {"file":relative,"path":str(p),"bytes":len(content),"verified":True}
