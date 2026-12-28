"""Compare retrieval methods on the test questions.

Run from backend/:  python -m app.evaluation.evaluate
"""
import json

from app import config
from app.services.embeddings import embed
from app.services.retriever import retrieve

QUESTIONS = config.BACKEND / "app/evaluation/test_questions.json"
CODES = {"FDW": "-FDW-", "PAY": "-PAY-", "CC": "-CC-", "SAV": "-SAV-", "PL": "-PL-", "KYC": "-KYC-"}


def is_relevant(chunk, question):
    for source in question["sources"]:
        doc, section = source.split(":")
        if CODES[doc] not in chunk["id"]:
            continue
        if f":policy:{section}:" in chunk["id"]:
            return True
        if chunk["type"] == "faq" and all(f.lower() in chunk["text"].lower() for f in question["facts"]):
            return True
    return False


def main():
    everything = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    questions = [q for q in everything if q["sources"]]      # unanswerable ones have no right chunk
    queries = [" ".join(q.get("history", []) + [q["question"]]) for q in questions]
    vectors = embed(queries, "RETRIEVAL_QUERY")              # one batch, so we stay within limits

    report = {}
    print(f"{'method':8} {'hit@1':>6} {'hit@5':>6} {'MRR':>6}   ({len(questions)} questions)")
    for mode in ("vector", "bm25", "hybrid"):
        ranks, missed = [], []
        for i, (question, query) in enumerate(zip(questions, queries)):
            found = retrieve(query, k=5, mode=mode, vector=vectors[i:i + 1])
            rank = next((n for n, c in enumerate(found, 1) if is_relevant(c, question)), None)
            ranks.append(rank)
            if rank is None:
                missed.append(question["id"])
        total = len(ranks)
        report[mode] = {"hit@1": sum(r == 1 for r in ranks) / total,
                        "hit@5": sum(r is not None for r in ranks) / total,
                        "mrr": sum(1 / r for r in ranks if r) / total,
                        "missed": missed}
        m = report[mode]
        print(f"{mode:8} {m['hit@1']:6.2f} {m['hit@5']:6.2f} {m['mrr']:6.2f}   missed: {missed}")

    out = config.BACKEND / "app/evaluation/retrieval_results.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()