import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.services.chunking import split_text  # noqa: E402


def test_short_section_stays_whole():
    assert split_text("one two three") == ["one two three"]


def test_long_table_repeats_its_header_and_loses_no_row():
    rows = [f"| row{i} | value |" for i in range(30)]
    parts = split_text("\n".join(["| name | amount |"] + rows), max_words=40)
    assert len(parts) > 1
    assert all(part.startswith("| name | amount |") for part in parts)
    assert all(any(row in part for part in parts) for row in rows)