"""Step 1: PDFs -> clean, de-duplicated records with source metadata.

Run from backend/:  python -m app.services.preprocessing
"""
import collections
import json
import re
from pathlib import Path

from app.services.document_loader import FAQ_START, read_pdf, split_sections, unwrap

DATA = Path(__file__).resolve().parents[2] / "data"
OUT = DATA / "records.jsonl"


def parse_faq(section):
    entries = []
    for page, line in section["lines"]:
        if FAQ_START.match(line):
            entries.append({"page": page, "text": line})
        elif entries and not line.startswith("- "):      # bullets are synthetic metadata
            entries[-1]["text"] += " " + line
    for entry in entries:
        match = re.match(r"^Q(\d{3}):\s*(.*?)\s*\([^()]*(?:case|query|inquiry|item)\s+\d+\)\s*(.*)$", entry["text"])
        if not match:
            raise ValueError(f"Unparsed FAQ entry: {entry['text'][:120]}")
        qid, question, answer = match.groups()
        answer = re.split(r"\s*\[Reference", answer)[0]
        # The FAQ's section numbers are unreliable, so remove them rather than let the LLM cite them.
        answer = re.sub(r"^(Under|As per|According to)\b[^,]*?Section [\d.]+[^,]*,\s*", "", answer)
        answer = re.sub(r"^(No\. )Under Section [\d.]+[^,]*,\s*", r"\1", answer)
        answer = re.sub(r",?\s*(as outlined in|as detailed in|as per|under) Section [\d.]+", "", answer, flags=re.I)
        yield qid, question, answer[0].upper() + answer[1:], entry["page"]


def template_key(section):
    """Two sections are duplicates if they differ only in their own numbering."""
    n = section["section"]
    text = section["title"] + "\n" + "\n".join(l for _, l in section["lines"])
    text = re.sub(r"\b[A-Z]{2,}(?:-[A-Z]+)*-\d+\b", "CODE", text)      # FB-OPS-016, MET-PL-1501
    # Only numbering is replaced, never values: "Rule 10.1" changes, "₹10" does not.
    text = re.sub(rf"\b(Rule|Clause|Protocol|Guideline|Standard) {n}\.", r"\1 #.", text)
    return re.sub(rf"\bStandards {n}\b", "Standards #", text)


def build_records(meta, sections):
    policy, faq = {}, {}
    for s in sections:
        if "FAQ" in s["title"]:
            for qid, question, answer, page in parse_faq(s):
                key = (question.lower(), answer.lower())
                record = faq.setdefault(key, {**meta, "type": "faq", "section": s["section"],
                                              "title": question, "text": f"Q: {question}\nA: {answer}",
                                              "page": page, "duplicates": []})
                record["duplicates"].append(f"Q{qid}")
            continue
        body = "\n".join(l for _, l in s["lines"])
        if not body:                       # parent heading such as "Section 6" before "6.1"
            continue
        record = policy.setdefault(template_key(s), {**meta, "type": "policy", "section": s["section"],
                                                     "title": s["title"], "text": body,
                                                     "page": s["page"], "duplicates": []})
        if record["section"] != s["section"]:
            record["duplicates"].append(s["section"])
    return list(policy.values()) + list(faq.values())


def main():
    records = []
    for path in sorted(DATA.glob("*.pdf")):
        meta, lines = read_pdf(path)
        sections = split_sections(unwrap(lines))
        found = build_records(meta, sections)
        kinds = collections.Counter(r["type"] for r in found)
        print(f"{path.name}: {len(sections)} headings -> {kinds['policy']} policy + {kinds['faq']} FAQ records")
        records += found
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")
    words = sum(len(r["text"].split()) for r in records)
    print(f"Wrote {len(records)} records, {words} words -> {OUT.name}")


if __name__ == "__main__":
    main()
