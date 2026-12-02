"""Builds Project_Report.docx from report_content.py.

    report_build\\venv\\Scripts\\python report_build\\build_report.py

Pass --pages to convert the result to PDF with LibreOffice, read the page on
which every heading, table and figure falls, and rebuild with the page
numbers filled into the contents tables.
"""
from __future__ import annotations

import argparse
import importlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "Project_Report.docx"
PAGES_JSON = HERE / "page_numbers.json"
sys.path.insert(0, str(HERE))

FONT = "Times New Roman"
MONO = "Courier New"


# --------------------------------------------------------------------------- helpers
def set_cell_fill(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def set_table_borders(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


def set_table_full_width(table):
    tblPr = table._tbl.tblPr
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), "5000")
    w.set(qn("w:type"), "pct")
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tblPr.append(w)


TEXT_WIDTH_CM = 21.0 - 2 * 2.29


def set_col_widths(table, widths_cm, full_width=True):
    """Writes explicit grid widths (scaled to the text width) and a fixed layout,
    which both Word and LibreOffice honour."""
    if full_width:
        total = sum(widths_cm)
        widths_cm = [w * TEXT_WIDTH_CM / total for w in widths_cm]
    tbl = table._tbl
    grid = tbl.tblGrid
    cols = grid.findall(qn("w:gridCol"))
    for gc, w in zip(cols, widths_cm):
        gc.set(qn("w:w"), str(int(w * 567)))
    tblPr = tbl.tblPr
    for old in tblPr.findall(qn("w:tblW")):
        tblPr.remove(old)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
    tw.set(qn("w:type"), "dxa")
    tblPr.append(tw)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            if idx < len(widths_cm):
                cell.width = Cm(widths_cm[idx])


def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


def set_repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    trPr.append(el)


def set_row_height(row, cm):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:trHeight")
    h.set(qn("w:val"), str(int(cm * 567)))
    h.set(qn("w:hRule"), "atLeast")
    trPr.append(h)


def set_cell_valign_center(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    v = OxmlElement("w:vAlign")
    v.set(qn("w:val"), "center")
    tcPr.append(v)


def keep_with_next(paragraph):
    paragraph.paragraph_format.keep_with_next = True


def add_field(run, instr):
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    for el in (f1, it, f2, t, f3):
        run._r.append(el)


def set_run_font(run, name=FONT, size=None, bold=None, italic=None):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


INLINE_RE = re.compile(r"(\*\*.+?\*\*|`.+?`|\*[^*\s][^*]*?\*)")


def add_rich_text(paragraph, text, size=14, base_bold=False, font=FONT):
    """Supports **bold**, *italic* and `code` inline markup."""
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = paragraph.add_run(part[2:-2])
            set_run_font(r, font, size, bold=True)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            r = paragraph.add_run(part[1:-1])
            set_run_font(r, font, size, bold=base_bold, italic=True)
        elif part.startswith("`") and part.endswith("`"):
            r = paragraph.add_run(part[1:-1])
            set_run_font(r, MONO, size - 2, bold=base_bold)
        else:
            r = paragraph.add_run(part)
            set_run_font(r, font, size, bold=base_bold)


# --------------------------------------------------------------------------- builder
class ReportBuilder:
    def __init__(self, content, pages):
        self.c = content
        self.ph = content.PLACEHOLDERS
        self.pages = pages  # key -> page number (str)
        self.doc = Document()
        self.table_no = 0
        self.fig_counters = {}
        self.chapter = 0
        self.toc_entries = []   # (level, text)
        self.table_entries = []  # caption text
        self.fig_entries = []
        self._setup_styles()
        self._setup_page(self.doc.sections[0])

    # ---- setup
    def _setup_page(self, section):
        section.page_height = Cm(29.7)
        section.page_width = Cm(21.0)
        section.left_margin = Cm(2.29)
        section.right_margin = Cm(2.29)
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.29)
        section.header_distance = Cm(1.25)
        section.footer_distance = Cm(1.0)

    def _setup_styles(self):
        st = self.doc.styles
        normal = st["Normal"]
        normal.font.name = FONT
        normal.font.size = Pt(14)
        rpr = normal.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.insert(0, rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), FONT)
        pf = normal.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.line_spacing = 1.15
        pf.space_after = Pt(8)
        pf.space_before = Pt(0)

        def heading(name, size, align, before, after):
            s = st[name]
            s.font.name = FONT
            s.font.size = Pt(size)
            s.font.bold = True
            s.font.italic = False
            s.font.color.rgb = RGBColor(0, 0, 0)
            r = s.element.get_or_add_rPr()
            rf = r.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts")
                r.insert(0, rf)
            for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rf.set(qn(attr), FONT)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rf.get(qn(a)) is not None:
                    del rf.attrib[qn(a)]
            s.paragraph_format.alignment = align
            s.paragraph_format.space_before = Pt(before)
            s.paragraph_format.space_after = Pt(after)
            s.paragraph_format.keep_with_next = True
            s.paragraph_format.line_spacing = 1.15

        heading("Heading 1", 16, WD_ALIGN_PARAGRAPH.CENTER, 0, 12)
        heading("Heading 2", 15, WD_ALIGN_PARAGRAPH.LEFT, 12, 7)
        heading("Heading 3", 14, WD_ALIGN_PARAGRAPH.LEFT, 10, 6)

    # ---- primitives
    def para(self, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=14, bold=False, after=8, before=0, font=FONT):
        p = self.doc.add_paragraph()
        p.paragraph_format.alignment = align
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.space_before = Pt(before)
        add_rich_text(p, text, size=size, base_bold=bold, font=font)
        return p

    def centered(self, text, size=14, bold=False, after=6, before=0):
        return self.para(text, WD_ALIGN_PARAGRAPH.CENTER, size, bold, after, before)

    def page_break(self):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.add_run().add_break(WD_BREAK.PAGE)

    def front_title(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(14)
        r = p.add_run(text)
        set_run_font(r, FONT, 16, bold=True)
        return p

    def bullets(self, items, numbered=False):
        for i, item in enumerate(items, 1):
            p = self.doc.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(1.0))
            marker = f"{i}.\t" if numbered else "\u2022\t"
            r = p.add_run(marker)
            set_run_font(r, FONT, 14)
            add_rich_text(p, item, size=14)
        self.doc.paragraphs[-1].paragraph_format.space_after = Pt(8)

    def heading(self, text, level):
        h = self.doc.add_heading(level=level)
        r = h.add_run(text)
        set_run_font(r, FONT, {1: 16, 2: 15, 3: 14}[level], bold=True)
        r.font.color.rgb = RGBColor(0, 0, 0)
        if level >= 2:
            self.toc_entries.append((level, text))
        return h

    def caption(self, text):
        p = self.doc.add_paragraph()
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(10)
        r = p.add_run(text)
        set_run_font(r, FONT, 12, bold=True)
        return p

    def table(self, title, headers, rows, widths=None, font_size=12, caption=True):
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(t)
        set_table_full_width(t)
        hdr = t.rows[0]
        set_repeat_header(hdr)
        for i, h in enumerate(headers):
            cell = hdr.cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            add_rich_text(p, h, size=font_size, base_bold=True)
            set_cell_fill(cell, "D9E2F3")
        for row in rows:
            cells = t.add_row().cells
            set_row_cant_split(t.rows[-1])
            for i, val in enumerate(row):
                cell = cells[i]
                cell.text = ""
                lines = str(val).split("\n")
                for li, line in enumerate(lines):
                    p = cell.paragraphs[0] if li == 0 else cell.add_paragraph()
                    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.space_after = Pt(2)
                    p.paragraph_format.line_spacing = 1.0
                    add_rich_text(p, line, size=font_size)
        set_col_widths(t, widths or [1] * len(headers))
        if caption:
            self.table_no += 1
            cap = f"Table {self.table_no}: {title}"
            self.table_entries.append(cap)
            self.caption(cap)
        return t

    def figure(self, ftype, prompt_label, prompt, title):
        n = self.fig_counters.get(self.chapter, 0) + 1
        self.fig_counters[self.chapter] = n
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(t)
        set_table_full_width(t)
        row = t.rows[0]
        set_row_height(row, 7.0)
        set_row_cant_split(row)
        set_col_widths(t, [1])
        cell = row.cells[0]
        set_cell_fill(cell, "F2F2F2")
        set_cell_valign_center(cell)
        lines = ["[FIGURE PLACEHOLDER]", f"Type: {ftype}", f"{prompt_label}: {prompt}"]
        cell.text = ""
        for i, line in enumerate(lines):
            p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_with_next = True
            r = p.add_run(line)
            set_run_font(r, FONT, 11 if i == 2 else 12, bold=(i == 0))
        cap = f"Figure {self.chapter}.{n}: {title}"
        self.fig_entries.append(cap)
        self.caption(cap)

    def logo_box(self, label, width_cm=3.6, height_cm=3.0, cell=None):
        target = cell
        target.text = ""
        set_cell_fill(target, "F2F2F2")
        set_cell_valign_center(target)
        for i, line in enumerate(["[FIGURE PLACEHOLDER]", "Type: logo", f"{label}: Insert official logo"]):
            p = target.paragraphs[0] if i == 0 else target.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(line)
            set_run_font(r, FONT, 9, bold=(i == 0))

    def code(self, label, text):
        lp = self.doc.add_paragraph()
        lp.paragraph_format.space_after = Pt(2)
        lp.paragraph_format.keep_with_next = True
        r = lp.add_run(label)
        set_run_font(r, FONT, 12, bold=True, italic=True)
        t = self.doc.add_table(rows=1, cols=1)
        set_table_borders(t)
        set_table_full_width(t)
        set_col_widths(t, [1])
        cell = t.rows[0].cells[0]
        set_cell_fill(cell, "FAFAFA")
        cell.text = ""
        for i, line in enumerate(text.rstrip("\n").split("\n")):
            p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(line if line else " ")
            set_run_font(r, MONO, 10)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    # ---- front matter
    def cover(self):
        ph = self.ph
        self.centered("VISVESVARAYA TECHNOLOGICAL UNIVERSITY", 16, True, 0)
        self.centered("BELAGAVI-590018", 14, True, 6)
        t = self.doc.add_table(rows=1, cols=3)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_row_height(t.rows[0], 2.6)
        self.logo_box("VTU logo", cell=t.rows[0].cells[1])
        set_col_widths(t, [5.5, 5.4, 5.5])
        self.centered("", 6, after=2)
        self.centered("A Project Report on", 14, False, 4)
        self.centered(f"\u201c{ph['PROJECT_TITLE']}\u201d", 18, True, 8)
        self.centered(
            "Submitted in Partial Fulfilment of the Requirements for the Award of the Degree of",
            12, False, 2)
        self.centered("BACHELOR OF ENGINEERING", 14, True, 2)
        self.centered("in", 12, False, 2)
        self.centered("COMPUTER SCIENCE AND ENGINEERING", 14, True, 2)
        self.centered(f"{ph['SEMESTER']}, Academic Year {ph['ACADEMIC_YEAR']}", 12, False, 8)
        self.centered("Submitted by", 13, True, 2)
        st = self.doc.add_table(rows=0, cols=2)
        st.alignment = WD_TABLE_ALIGNMENT.CENTER
        for name, usn in ph["STUDENTS"]:
            cells = st.add_row().cells
            for c, txt, al in ((cells[0], name, WD_ALIGN_PARAGRAPH.LEFT), (cells[1], usn, WD_ALIGN_PARAGRAPH.RIGHT)):
                c.text = ""
                p = c.paragraphs[0]
                p.paragraph_format.alignment = al
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(txt)
                set_run_font(r, FONT, 13, bold=True)
        set_col_widths(st, [7.0, 4.5], full_width=False)
        self.centered("", 6, after=2)
        self.centered("Under the guidance of", 13, False, 2)
        self.centered(ph["GUIDE_NAME"], 13, True, 0)
        self.centered("Department of Computer Science and Engineering", 12, False, 6)
        lt = self.doc.add_table(rows=1, cols=3)
        lt.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_row_height(lt.rows[0], 2.3)
        for cell, label in zip(lt.rows[0].cells, ("NBA logo", "College logo", "NAAC logo")):
            self.logo_box(label, cell=cell)
        set_col_widths(lt, [5.4, 5.4, 5.4])
        self.centered("", 6, after=2)
        self.centered("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 13, True, 0)
        self.centered("GURU NANAK DEV ENGINEERING COLLEGE, BIDAR-585401, KARNATAKA", 13, True, 0)
        self.centered(f"{ph['ACADEMIC_YEAR']}", 13, True, 0)
        self.page_break()

    def letterhead(self):
        self.centered("GURU NANAK DEV ENGINEERING COLLEGE, BIDAR-585401, KARNATAKA", 14, True, 0)
        self.centered("Approved by AICTE, New Delhi and Affiliated to VTU, Belagavi", 11, False, 0)
        self.centered("Phone: 08482-226949, Website: www.gndecb.ac.in", 11, False, 4)
        self.centered("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 13, True, 0)
        self.centered("Accredited by NBA, New Delhi, Accredited by NAAC with A+ Grade", 11, False, 4)
        lt = self.doc.add_table(rows=1, cols=3)
        lt.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_row_height(lt.rows[0], 2.2)
        for cell, label in zip(lt.rows[0].cells, ("NBA logo", "College logo", "NAAC logo")):
            self.logo_box(label, cell=cell)
        set_col_widths(lt, [5.4, 5.4, 5.4])

    def certificate(self):
        ph = self.ph
        self.letterhead()
        self.centered("", 6, after=2)
        self.front_title("CERTIFICATE")
        names = ", ".join(f"{n} ({u})" for n, u in ph["STUDENTS"][:-1]) + \
            f" and {ph['STUDENTS'][-1][0]} ({ph['STUDENTS'][-1][1]})"
        self.para(
            f"This is to certify that the project work entitled \u201c{ph['PROJECT_TITLE']}\u201d is a bonafide "
            f"work carried out by {names}, bonafide students of Guru Nanak Dev Engineering College, Bidar, in "
            f"partial fulfilment for the award of the degree of Bachelor of Engineering in Computer Science and "
            f"Engineering of Visvesvaraya Technological University, Belagavi, during the academic year "
            f"{ph['ACADEMIC_YEAR']}. It is certified that all corrections and suggestions indicated during "
            f"internal assessment have been incorporated in the report deposited in the departmental library. "
            f"The project report has been approved as it satisfies the academic requirements in respect of the "
            f"project work prescribed for the said degree.", size=13)
        self.centered("", 8, after=18)
        t = self.doc.add_table(rows=3, cols=3)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        rows = [
            ["Signature of the Guide", "Signature of the HOD", "Signature of the Principal"],
            [ph["GUIDE_NAME"], ph["HOD"], ph["PRINCIPAL"]],
            ["Guide", "Head of the Department", "Principal"],
        ]
        for ri, row in enumerate(rows):
            for ci, txt in enumerate(row):
                cell = t.rows[ri].cells[ci]
                cell.text = ""
                p = cell.paragraphs[0]
                p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_after = Pt(0)
                r = p.add_run(txt)
                set_run_font(r, FONT, 12, bold=(ri != 2))
        set_col_widths(t, [1, 1, 1])
        self.centered("", 8, after=10)
        self.centered("External Viva", 13, True, 4)
        et = self.doc.add_table(rows=3, cols=3)
        set_table_borders(et)
        set_table_full_width(et)
        for ci, h in enumerate(["Sl. No.", "Name of the Examiner", "Signature with Date"]):
            c = et.rows[0].cells[ci]
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(h)
            set_run_font(r, FONT, 12, bold=True)
            set_cell_fill(c, "D9E2F3")
        for ri in (1, 2):
            set_row_height(et.rows[ri], 1.0)
            c = et.rows[ri].cells[0]
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(f"{ri}.")
            set_run_font(r, FONT, 12)
        set_col_widths(et, [2.0, 8.0, 6.4])
        self.page_break()

    def simple_front(self, title, paragraphs, tail=None):
        self.front_title(title)
        for ptxt in paragraphs:
            self.para(ptxt)
        if tail:
            tail()
        self.page_break()

    def student_signoff(self, right=True):
        self.centered("", 6, after=6)
        for name, usn in self.ph["STUDENTS"]:
            p = self.doc.add_paragraph()
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT if right else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(f"{name}  ({usn})")
            set_run_font(r, FONT, 13, bold=True)

    def contents_table(self, title, header2, entries, key_prefix):
        self.front_title(title)
        rows = []
        for i, (label, key) in enumerate(entries, 1):
            rows.append([str(i), label, self.pages.get(key, "")])
        self.table(title, ["Sl. No.", header2, "Page No."], rows, widths=[1.8, 12.4, 2.2], font_size=12, caption=False)
        self.page_break()

    # ---- body
    def render_blocks(self, blocks):
        for b in blocks:
            kind = b[0]
            if kind == "chapter":
                _, num, title = b
                self.chapter = num
                self.page_break()
                h = self.heading(f"CHAPTER {num}", 1)
                h.paragraph_format.space_after = Pt(2)
                h2 = self.heading(title, 1)
                self.toc_entries.append((1, f"CHAPTER {num}: {title}"))
            elif kind == "unnumbered":
                _, title = b
                self.chapter = 0
                self.page_break()
                self.heading(title, 1)
                self.toc_entries.append((1, title))
            elif kind == "h2":
                self.heading(b[1], 2)
            elif kind == "h3":
                self.heading(b[1], 3)
            elif kind == "p":
                self.para(b[1])
            elif kind == "bullets":
                self.bullets(b[1])
            elif kind == "numbered":
                self.bullets(b[1], numbered=True)
            elif kind == "table":
                _, title, headers, rows = b[:4]
                widths = b[4] if len(b) > 4 else None
                self.table(title, headers, rows, widths)
            elif kind == "figure":
                _, ftype, label, prompt, title = b
                self.figure(ftype, label, prompt, title)
            elif kind == "code":
                self.code(b[1], b[2])
            elif kind == "refs":
                for i, ref in enumerate(b[1], 1):
                    p = self.doc.add_paragraph()
                    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                    p.paragraph_format.left_indent = Cm(1.0)
                    p.paragraph_format.first_line_indent = Cm(-1.0)
                    p.paragraph_format.space_after = Pt(6)
                    add_rich_text(p, f"[{i}]\u00a0\u00a0{ref}", size=13)
            else:
                raise ValueError(f"unknown block {kind}")

    def header_footer(self, section):
        section.different_first_page_header_footer = False
        hdr = section.header
        hdr.is_linked_to_previous = False
        hp = hdr.paragraphs[0]
        hp.text = ""
        hp.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r = hp.add_run(self.ph["SHORT_TITLE"])
        set_run_font(r, FONT, 11)
        # bottom border under header
        pPr = hp._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        b = OxmlElement("w:bottom")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "6")
        b.set(qn("w:space"), "1")
        b.set(qn("w:color"), "000000")
        bdr.append(b)
        pPr.append(bdr)

        ftr = section.footer
        ftr.is_linked_to_previous = False
        fp = ftr.paragraphs[0]
        fp.text = ""
        fp.paragraph_format.tab_stops.add_tab_stop(Cm(16.42), alignment=2)  # right tab
        pPr = fp._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        t = OxmlElement("w:top")
        t.set(qn("w:val"), "single")
        t.set(qn("w:sz"), "6")
        t.set(qn("w:space"), "1")
        t.set(qn("w:color"), "000000")
        bdr.append(t)
        pPr.append(bdr)
        r = fp.add_run("Department of Computer Science & Engineering, GNDECB\tPage ")
        set_run_font(r, FONT, 11)
        r2 = fp.add_run()
        set_run_font(r2, FONT, 11)
        add_field(r2, "PAGE")
        # page numbering restarts at 1 for Chapter 1
        sectPr = section._sectPr
        pg = OxmlElement("w:pgNumType")
        pg.set(qn("w:start"), "1")
        sectPr.append(pg)

    def build(self):
        c = self.c
        ph = self.ph
        self.cover()
        self.certificate()
        self.simple_front("ACKNOWLEDGEMENT", c.ACKNOWLEDGEMENT, tail=lambda: self.student_signoff())
        def kw():
            self.para(f"**Keywords:** {c.KEYWORDS}")
        self.simple_front("ABSTRACT", c.ABSTRACT, tail=kw)

        def decl_tail():
            self.para(f"**Place:** {ph['PLACE']}", align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
            self.para(f"**Date:** {ph['DATE']}", align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
            self.student_signoff()
        self.simple_front("DECLARATION", c.declaration(ph), tail=decl_tail)

        # Pre-render body into a scratch builder to collect TOC/table/figure lists
        scratch = ReportBuilder.__new__(ReportBuilder)
        scratch.__dict__.update(dict(c=c, ph=ph, pages=self.pages, doc=Document(), table_no=0,
                                     fig_counters={}, chapter=0, toc_entries=[], table_entries=[], fig_entries=[]))
        scratch._setup_styles()
        scratch.render_blocks(c.BODY)

        toc = [(("    " if lvl == 2 else "") + txt, f"toc:{txt}") for lvl, txt in scratch.toc_entries if lvl <= 2]
        self.contents_table("TABLE OF CONTENTS", "Contents", toc, "toc")
        self.contents_table("LIST OF TABLES", "Title", [(t, f"tab:{t.split(':')[0]}") for t in scratch.table_entries], "tab")
        self.contents_table("LIST OF FIGURES", "Title", [(f, f"fig:{f.split(':')[0]}") for f in scratch.fig_entries], "fig")

        # remove trailing page break paragraph: new section starts the body
        last = self.doc.paragraphs[-1]
        last._p.getparent().remove(last._p)
        new_sec = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._setup_page(new_sec)
        self.header_footer(new_sec)
        # front-matter section: blank header/footer
        first = self.doc.sections[0]
        first.header.is_linked_to_previous = False
        first.footer.is_linked_to_previous = False
        # body: first chapter must not add another page break
        body = list(c.BODY)
        self._first_chapter = True
        orig_pb = self.page_break

        def pb_once():
            if self._first_chapter:
                self._first_chapter = False
                return
            orig_pb()
        self.page_break = pb_once
        self.render_blocks(body)
        self.page_break = orig_pb
        return self.doc


def find_soffice():
    for cand in (shutil.which("soffice"), r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"):
        if cand and Path(cand).exists():
            return cand
    return None


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def compute_pages(docx_path, body_offset_text="CHAPTER 1"):
    """Converts to PDF and maps each heading/caption to its printed page number."""
    soffice = find_soffice()
    if not soffice:
        print("LibreOffice not found; page numbers left blank")
        return None
    outdir = HERE / "pdf"
    outdir.mkdir(exist_ok=True)
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(docx_path)],
                   check=True, capture_output=True, timeout=300)
    pdf = outdir / (Path(docx_path).stem + ".pdf")
    from pypdf import PdfReader
    reader = PdfReader(str(pdf))
    texts = [norm(p.extract_text() or "") for p in reader.pages]
    # printed page = physical index - index of first body page + 1
    first_body = None
    for i, t in enumerate(texts):
        if "chapter 1" in t and "introduction" in t and "table of contents" not in t and "sl. no." not in t:
            first_body = i
            break
    return reader, texts, first_body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", action="store_true", help="fill page numbers via LibreOffice (two passes)")
    args = ap.parse_args()

    content = importlib.import_module("report_content")
    pages = {}
    if PAGES_JSON.exists() and not args.pages:
        pages = json.loads(PAGES_JSON.read_text(encoding="utf-8"))

    b = ReportBuilder(content, pages)
    doc = b.build()
    doc.save(OUT)
    print(f"saved {OUT}  tables={b.table_no}  figures={len(b.fig_entries)}")

    if args.pages:
        res = compute_pages(OUT)
        if res is None:
            return
        reader, texts, first_body = res
        if first_body is None:
            print("could not locate Chapter 1 in PDF")
            return
        body_texts = texts[first_body:]
        pages = {}

        def locate(needle, start=0):
            n = norm(needle)
            for i in range(start, len(body_texts)):
                if n in body_texts[i]:
                    return i
            return None

        # headings in order, searched sequentially
        cursor = 0
        for lvl, txt in b.toc_entries:
            if lvl > 2:
                continue
            needle = txt.split(": ", 1)[1] if txt.startswith("CHAPTER ") else txt
            idx = locate(needle[:60], cursor)
            if idx is not None:
                pages[f"toc:{txt}"] = str(idx + 1)
                cursor = idx
        for cap in b.table_entries:
            idx = locate(cap[:50])
            if idx is not None:
                pages[f"tab:{cap.split(':')[0]}"] = str(idx + 1)
        for cap in b.fig_entries:
            idx = locate(cap[:50])
            if idx is not None:
                pages[f"fig:{cap.split(':')[0]}"] = str(idx + 1)
        PAGES_JSON.write_text(json.dumps(pages, indent=1), encoding="utf-8")
        total = sum(1 for lvl, _ in b.toc_entries if lvl <= 2) + len(b.table_entries) + len(b.fig_entries)
        print(f"located {len(pages)}/{total} entries; rebuilding with page numbers")
        b2 = ReportBuilder(content, pages)
        b2.build().save(OUT)
        print(f"saved {OUT} with page numbers; PDF pages: {len(texts)}; body starts at PDF page {first_body + 1}")


if __name__ == "__main__":
    main()
