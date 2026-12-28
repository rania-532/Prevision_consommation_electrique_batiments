"""hit@k selon la taille des morceaux. Usage : python -m maintai.rag.evaluate"""
import json
from pathlib import Path

from maintai.rag.index import Index, chunk_corpus


def hit_at(index: Index, questions: list[dict], k: int) -> float:
    hits = sum(any(c.source == q["source"] for c, _ in index.search(q["question"], k))
               for q in questions)
    return hits / len(questions)


def main() -> None:
    lines = Path("rag_eval/questions.jsonl").read_text(encoding="utf-8").splitlines()
    questions = [json.loads(line) for line in lines if line.strip()]
    for size in (30, 80, 150):
        index = Index(chunk_corpus(Path("corpus"), size))
        print(f"{size} mots : hit@1={hit_at(index, questions, 1):.2f} "
              f"hit@3={hit_at(index, questions, 3):.2f} ({len(questions)} questions)")


if __name__ == "__main__":
    main()
