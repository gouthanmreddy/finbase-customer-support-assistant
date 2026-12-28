import json
from pathlib import Path

RECORDS = [json.loads(line) for line in
           (Path(__file__).parent.parent / "backend" / "data" / "records.jsonl").read_text(encoding="utf-8").splitlines()]
ALL_TEXT = "\n".join(r["text"] for r in RECORDS)


def find(code, section):
    return next(r for r in RECORDS if r["type"] == "policy" and code in r["doc_code"] and r["section"] == section)


def test_rupee_sign_restored():
    assert "₹25,000" in find("-PL-", "2")["text"]
    assert "■" not in ALL_TEXT and "cid:" not in ALL_TEXT


def test_foreclosure_is_in_section_6_2():
    assert "3% of the outstanding principal" in find("-PL-", "6.2")["text"]


def test_faq_keeps_all_entries_but_no_section_numbers():
    faqs = [r for r in RECORDS if r["type"] == "faq"]
    assert sum(len(r["duplicates"]) for r in faqs) == 600
    assert not any("Section " in r["text"] for r in faqs)


def test_table_rows_survive():
    assert "| PL-MICRO | ₹50,000 | ₹1,50,000 |" in find("-PL-", "3")["text"]
