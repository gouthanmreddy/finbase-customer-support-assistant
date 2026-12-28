"""Step 2: records -> chunks that are ready to embed.

Run from backend/:  python -m app.services.chunking
"""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
MAX_WORDS = 180
SUBHEADING = re.compile(r"^\d+\.\d+ ")


def words(lines):
    return sum(len(line.split()) for line in lines)


def split_text(text, max_words=MAX_WORDS):
    """Split only long sections, at line boundaries and preferably at subheadings."""
    lines = text.split("\n")
    if words(lines) <= max_words:
        return [text]

    parts, current, subheading, table_header = [], [], None, None
    for line in lines:
        is_subheading = bool(SUBHEADING.match(line))
        if not line.startswith("|"):
            table_header = None
        elif table_header is None:
            table_header = line

        too_long = words(current + [line]) > max_words
        new_topic = is_subheading and words(current) > max_words // 2
        if current and (too_long or new_topic):
            parts.append("\n".join(current))
            # Repeat the context the next part would otherwise lose.
            current = [] if is_subheading or not subheading else [subheading]
            if table_header and table_header != line:
                current.append(table_header)
        if is_subheading:
            subheading = line
        current.append(line)
    parts.append("\n".join(current))
    return parts


def make_chunks(record):
    if record["type"] == "faq":
        source = f"{record['doc_title']}, FAQ"
        heading, parts = source, [record["text"]]
    else:
        source = f"{record['doc_title']}, Section {record['section']}"
        heading = f"{source}: {record['title']}"
        parts = split_text(record["text"])

    for number, part in enumerate(parts, 1):
        yield {
            "id": f"{record['doc_code']}:{record['type']}:{record['duplicates'][0] if record['type'] == 'faq' else record['section']}:{number}",
            "text": f"{heading}\n{part}",       # heading is embedded too, so the topic is never lost
            "source": source,
            "type": record["type"],
            "doc_code": record["doc_code"],
            "file": record["file"],
            "page": record["page"],
        }


def main():
    records = [json.loads(line) for line in (DATA / "records.jsonl").read_text(encoding="utf-8").splitlines()]
    chunks = [chunk for record in records for chunk in make_chunks(record)]
    out = DATA / "chunks.jsonl"
    out.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks), encoding="utf-8")
    sizes = [len(c["text"].split()) for c in chunks]
    print(f"{len(records)} records -> {len(chunks)} chunks, largest {max(sizes)} words")


if __name__ == "__main__":
    main()