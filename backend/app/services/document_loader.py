"""Read a FinBase PDF into header metadata and a list of numbered sections."""
import re

import pdfplumber

SECTION = re.compile(r"^Section (\d+(?:\.\d+)?):\s*(.*)$")
FAQ_START = re.compile(r"^Q(\d{3}):\s*")
NEW_LINE = re.compile(r"^(- |\d+\. |\d+\.\d+ |Section \d|Q\d{3}:|\|)")


def fix_glyphs(obj):
    """The rupee sign is drawn as ZapfDingbats 'n' (a black box). Restore it."""
    if obj.get("object_type") == "char" and "Dingbats" in obj["fontname"] and obj["text"] == "n":
        obj["text"] = "₹"
    return obj


def to_markdown(rows):
    cells = [[" ".join((c or "").split()) for c in row] for row in rows]
    return ["| " + " | ".join(row) + " |" for row in cells]


def page_blocks(page):
    """Text lines and tables of one page, in reading order."""
    for char in page.chars:
        fix_glyphs(char)
    tables = page.find_tables()
    boxes = [t.bbox for t in tables]

    def outside_tables(o):
        if o.get("object_type") != "char":
            return True
        y = (o["top"] + o["bottom"]) / 2
        return not any(top <= y <= bottom for _, top, _, bottom in boxes)

    blocks = [(l["top"], [l["text"]]) for l in page.filter(outside_tables).extract_text_lines()]
    blocks += [(t.bbox[1], to_markdown(t.extract())) for t in tables]
    return [line for _, lines in sorted(blocks, key=lambda b: b[0]) for line in lines]


def read_pdf(path):
    """Return the header metadata and a list of (page_number, line)."""
    lines = []
    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages, 1):
            for line in page_blocks(page):
                line = line.replace("(cid:127)", "-").replace("**", "").replace("`", "").strip()
                if line:
                    lines.append((number, line))
    text = [l for _, l in lines[:12]]
    code = next(l.split(":", 1)[1].strip() for l in text if l.startswith("Document Code"))
    return {"doc_title": text[0], "doc_code": code, "file": path.name}, lines


def unwrap(lines):
    """Re-join sentences that the PDF layout broke across lines."""
    out = []
    for page, line in lines:
        previous = out[-1][1] if out else ""
        if out and not NEW_LINE.match(line) and not SECTION.match(previous) and not previous.startswith("|"):
            out[-1] = (out[-1][0], f"{previous} {line}")
        else:
            out.append((page, line))
    return out


def split_sections(lines):
    """Group lines by section heading; everything before Section 1 (cover, TOC) is dropped."""
    sections, current = [], None
    for page, line in lines:
        match = SECTION.match(line)
        if match:
            current = {"section": match[1], "title": match[2].strip(), "lines": [], "page": page}
            sections.append(current)
        elif current:
            current["lines"].append((page, line))
    return sections
