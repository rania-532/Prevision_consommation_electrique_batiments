"""Découpage du corpus et recherche par similarité (TF-IDF, hors ligne)."""
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer


@dataclass(frozen=True)
class Chunk:
    source: str
    text: str


def chunk_corpus(folder: Path, words: int = 80) -> list[Chunk]:
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        tokens = path.read_text(encoding="utf-8").split()
        step = max(1, words - words // 5)  # recouvrement de 20 %
        for start in range(0, len(tokens), step):
            chunks.append(Chunk(path.name, " ".join(tokens[start:start + words])))
            if start + words >= len(tokens):
                break
    return chunks


class Index:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        # n-grammes de caractères : tolère pluriels et variantes du français
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                                          strip_accents="unicode")
        self.matrix = self.vectorizer.fit_transform(c.text for c in chunks)

    def search(self, question: str, k: int = 3) -> list[tuple[Chunk, float]]:
        scores = (self.matrix @ self.vectorizer.transform([question]).T).toarray().ravel()
        order = scores.argsort()[::-1][:k]
        return [(self.chunks[i], float(scores[i])) for i in order]
