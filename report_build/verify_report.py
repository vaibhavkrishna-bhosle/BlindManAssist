"""Section 8 checks on Project_Report.docx."""
import json
import re
import subprocess
import sys
from pathlib import Path

from docx import Document

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import report_content as C  # noqa: E402

doc = Document(ROOT / "Project_Report.docx")
body = doc.element.body


def iter_text_blocks():
    """Paragraphs and table cells in document order."""
    for el in body.iterchildren():
        tag = el.tag.split("}")[1]
        if tag == "p":
            yield "p", "".join(t.text or "" for t in el.iter() if t.tag.endswith("}t"))
        elif tag == "tbl":
            rows = []
            for tr in el.iter():
                if tr.tag.endswith("}tr"):
                    cells = []
                    for tc in tr:
                        if tc.tag.endswith("}tc"):
                            cells.append("".join(t.text or "" for t in tc.iter() if t.tag.endswith("}t")))
                    rows.append(cells)
            yield "tbl", rows


blocks = list(iter_text_blocks())
paras = [t for k, t in blocks if k == "p"]
alltext = "\n".join(t if k == "p" else "\n".join(" | ".join(r) for r in t) for k, t in blocks)
problems = []

# 1. order of front matter and chapters
expected = ["CERTIFICATE", "ACKNOWLEDGEMENT", "ABSTRACT", "DECLARATION", "TABLE OF CONTENTS", "LIST OF TABLES",
            "LIST OF FIGURES"] + [f"CHAPTER {i}" for i in range(1, 11)] + ["CONCLUSION", "REFERENCES"]
positions = []
for title in expected:
    idx = next((i for i, p in enumerate(paras) if p.strip() == title), None)
    if idx is None:
        problems.append(f"missing heading {title}")
    positions.append(idx)
if [p for p in positions if p is not None] != sorted(p for p in positions if p is not None):
    problems.append("front matter / chapters out of order")
chapter_titles = ["INTRODUCTION", "LITERATURE SURVEY", "ABOUT THE DOMAIN", "METHODOLOGY", "DATASET",
                  "REQUIREMENT ANALYSIS", "DESIGN", "IMPLEMENTATION", "TESTING", "INTERPRETATION OF RESULTS"]
for i, t in enumerate(chapter_titles, 1):
    idx = paras.index(f"CHAPTER {i}")
    if paras[idx + 1].strip() != t:
        problems.append(f"chapter {i} title mismatch: {paras[idx + 1]}")
heading_styles = [(p.style.name, p.text) for p in doc.paragraphs if p.style.name.startswith("Heading")]
h1 = [t for s, t in heading_styles if s == "Heading 1"]
print("Heading 1 count:", len(h1), "| Heading 2:", sum(1 for s, _ in heading_styles if s == "Heading 2"),
      "| Heading 3:", sum(1 for s, _ in heading_styles if s == "Heading 3"))

# 2. table captions consecutive and listed
caps = [p for p in paras if re.match(r"^Table \d+: ", p)]
nums = [int(re.match(r"Table (\d+)", c).group(1)) for c in caps]
if nums != list(range(1, len(nums) + 1)):
    problems.append(f"table numbers not consecutive: {nums}")
figcaps = [p for p in paras if re.match(r"^Figure \d+\.\d+: ", p)]
lists = {}
for k, t in blocks:
    if k == "tbl" and t and t[0][:2] == ["Sl. No.", "Title"]:
        lists.setdefault("tab" if any(r[1].startswith("Table") for r in t[1:]) else "fig", t[1:])
    if k == "tbl" and t and t[0][:2] == ["Sl. No.", "Contents"]:
        lists["toc"] = t[1:]
lt = [r[1] for r in lists.get("tab", [])]
lf = [r[1] for r in lists.get("fig", [])]
if lt != caps:
    problems.append("list of tables does not match captions")
if lf != figcaps:
    problems.append("list of figures does not match captions")
# figure numbering per chapter consecutive
per = {}
for c in figcaps:
    ch, n = map(int, re.match(r"Figure (\d+)\.(\d+)", c).groups())
    per.setdefault(ch, []).append(n)
for ch, ns in per.items():
    if ns != list(range(1, len(ns) + 1)):
        problems.append(f"figure numbers in chapter {ch} not consecutive: {ns}")
# every table/figure introduced in text before it
for c in caps:
    n = re.match(r"(Table \d+)", c).group(1)
    if not re.search(re.escape(n) + r"(?!\d)(?!:)", alltext):
        problems.append(f"{n} never referred to in text")
for c in figcaps:
    n = re.match(r"(Figure \d+\.\d+)", c).group(1)
    num = n.split()[1]
    if not re.search(r"Figures? (?:[\d.]+(?:,| and) )*" + re.escape(num) + r"(?![\d.])(?!:)", alltext.replace(c, "")):
        problems.append(f"{n} never referred to in text")
print(f"tables: {len(caps)}  figures: {len(figcaps)}  figure placeholders: {alltext.count('[FIGURE PLACEHOLDER]')}")

# 3. page numbers filled
for name, rows in lists.items():
    empty = [r[1] for r in rows if not r[2].strip()]
    if empty:
        problems.append(f"{name}: {len(empty)} entries without page number")

# 4. citations
ref_idx = paras.index("REFERENCES")
before_refs = "\n".join(paras[:ref_idx]) + "\n" + "\n".join(
    "\n".join(" | ".join(r) for r in t) for k, t in blocks
    if k == "tbl" and not (len(t) == 1 and len(t[0]) == 1))  # skip code boxes and placeholders
cited = set()
for m in re.finditer(r"\[(\d+(?:\s*[,\u2013-]\s*\d+)*)\]", before_refs):
    for part in re.split(r"\s*,\s*", m.group(1)):
        if re.search(r"[\u2013-]", part):
            a, b = map(int, re.split(r"[\u2013-]", part))
            cited.update(range(a, b + 1))
        else:
            cited.add(int(part))
nrefs = len(C.REFERENCES)
missing = sorted(cited - set(range(1, nrefs + 1)))
uncited = sorted(set(range(1, nrefs + 1)) - cited)
if missing:
    problems.append(f"citations without reference: {missing}")
if uncited:
    problems.append(f"references never cited: {uncited}")
print(f"references: {nrefs}; cited: {sorted(cited)}")
# chapter 2 works all in references
ch2 = paras[paras.index("CHAPTER 2"):paras.index("CHAPTER 3")]
for p in ch2:
    if p.startswith("Published in:"):
        if not re.search(r"\[\d+\]", p):
            problems.append(f"Chapter 2 work without citation: {p}")

# 5. Chapter 10 figure numbers vs recorded results
meas = (HERE / "measurements.md").read_text(encoding="utf-8") + json.dumps(
    json.loads((HERE / "measurements.json").read_text(encoding="utf-8")))
ch10_start = alltext.index("\nCHAPTER 10\n")
ch10_end = alltext.index("\nCONCLUSION")
ch10 = alltext[ch10_start:ch10_end]
allowed_design = {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16",
                  "18", "22", "23", "24", "25", "26", "27", "0.4", "0.8", "0.6", "0.2", "1.0", "1.3", "1.2", "0.611",
                  "50", "640", "416", "320", "100", "73", "2026", "30", "3.5", "48", "0.45", "0.3"}
for m in re.finditer(r"\[FIGURE PLACEHOLDER\][^\n|]*?(?:Image generation prompt|Capture instruction): ([^\n|]+)", ch10):
    pass
fig_texts = [t for k, t in blocks if k == "tbl" and len(t) == 1 and len(t[0]) == 1 and "FIGURE PLACEHOLDER" in t[0][0]]
ch10_figs = [t[0][0] for t in fig_texts if t[0][0] in ch10]
bad = set()
for f in ch10_figs:
    for num in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])", f):
        if num in allowed_design:
            continue
        if num not in meas:
            bad.add(num)
if bad:
    problems.append(f"chapter 10 figure numbers not in recorded results: {sorted(bad)}")
print(f"chapter 10 figures checked: {len(ch10_figs)}")

# 6. placeholders consistent
ph = C.PLACEHOLDERS
expect_counts = {}
for key in ("PROJECT_TITLE", "GUIDE_NAME"):
    expect_counts[ph[key]] = alltext.count(ph[key])
for n, u in ph["STUDENTS"]:
    expect_counts[n] = alltext.count(n)
    expect_counts[u] = alltext.count(u)
print("placeholder occurrences:", expect_counts)
for s, c in expect_counts.items():
    if c == 0:
        problems.append(f"placeholder {s} missing")
# names must appear with their own USN everywhere
for n, u in ph["STUDENTS"]:
    for m in re.finditer(re.escape(n), alltext):
        window = alltext[m.end():m.end() + 12]
        if u not in window:
            problems.append(f"{n} not followed by {u}")
stray = set(re.findall(r"\[(?:PROJECT|SHORT|STUDENT|USN|GUIDE)[^\]]*\]", alltext)) - set(
    [ph["PROJECT_TITLE"], ph["SHORT_TITLE"], ph["GUIDE_NAME"]] + [x for p in ph["STUDENTS"] for x in p])
if stray:
    problems.append(f"inconsistent placeholder spellings: {stray}")
# header on body section, none on front matter
secs = doc.sections
if len(secs) != 2:
    problems.append(f"expected 2 sections, found {len(secs)}")
else:
    if any(p.text.strip() for p in secs[0].header.paragraphs) or any(p.text.strip() for p in secs[0].footer.paragraphs):
        problems.append("front matter has header/footer text")
    if secs[1].header.paragraphs[0].text.strip() != ph["SHORT_TITLE"]:
        problems.append("body header is not the short title")
    if "Department of Computer Science & Engineering, GNDECB" not in secs[1].footer.paragraphs[0].text:
        problems.append("footer text missing")
for k in ("HOD", "PRINCIPAL", "COORDINATOR"):
    if ph[k] not in alltext:
        problems.append(f"{k} name missing")

# 7. page numbers in TOC match a fresh PDF of the final file
soffice = r"C:\Program Files\LibreOffice\program\soffice.exe"
outdir = HERE / "pdf_verify"
outdir.mkdir(exist_ok=True)
subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(outdir),
                str(ROOT / "Project_Report.docx")], check=True, capture_output=True, timeout=300)
from pypdf import PdfReader  # noqa: E402
pages = [re.sub(r"\s+", " ", p.extract_text() or "").lower() for p in PdfReader(str(outdir / "Project_Report.pdf")).pages]
first_body = next(i for i, t in enumerate(pages) if "chapter 1" in t and "introduction" in t and "sl. no." not in t)
checked = mism = 0
for name, rows in lists.items():
    for r in rows:
        label = r[1].strip()
        if name == "toc" and label.startswith("CHAPTER"):
            label = label.split(": ", 1)[1]
        pg = int(r[2]) if r[2].strip().isdigit() else None
        if pg is None:
            continue
        txt = pages[first_body + pg - 1]
        checked += 1
        if re.sub(r"\s+", " ", label[:40]).lower() not in txt:
            mism += 1
            problems.append(f"page number mismatch: {label[:50]} -> {pg}")
print(f"page numbers verified against fresh PDF: {checked}, mismatches: {mism}; total PDF pages {len(pages)}")

print("\nPROBLEMS:" if problems else "\nALL CHECKS PASSED")
for p in problems:
    print(" -", p)
