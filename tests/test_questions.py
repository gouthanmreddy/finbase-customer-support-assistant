"""Guards the answer key: every expected fact must exist in the section it is credited to."""
import json
from pathlib import Path

BACKEND = Path(__file__).parent.parent / "backend"
QUESTIONS = json.loads((BACKEND / "app/evaluation/test_questions.json").read_text(encoding="utf-8"))
CHUNKS = [json.loads(line) for line in (BACKEND / "data/chunks.jsonl").read_text(encoding="utf-8").splitlines()]
DOCS = {"FDW": "-FDW-", "PAY": "-PAY-", "CC": "-CC-", "SAV": "-SAV-", "PL": "-PL-", "KYC": "-KYC-"}


def section_text(source):
    doc, section = source.split(":")
    return "\n".join(c["text"] for c in CHUNKS
                     if DOCS[doc] in c["id"] and f":policy:{section}:" in c["id"])


def test_every_fact_is_in_its_sources():
    for q in QUESTIONS:
        texts = [section_text(source) for source in q["sources"]]
        assert all(texts), f"Q{q['id']} points at a missing section"
        for fact in q["facts"]:
            assert any(fact.lower() in t.lower() for t in texts), f"Q{q['id']}: {fact!r} not found"