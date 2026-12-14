"""Chunk the docs and retrieve with BM25. Pure Python, no embeddings, no cost, so you can
measure retrieval on its own before a model ever sees a chunk."""
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

DOCS = Path(__file__).parent / "docs"
WORD = re.compile(r"[a-z0-9][a-z0-9.\-/]*")
STOP = set("a an and are as at be by for from in is it of on or that the this to with when what how do does i my you your".split())


def tokens(text: str) -> list[str]:
    return [t.strip(".-/") for t in WORD.findall(text.lower()) if t not in STOP]


@dataclass
class Chunk:
    id: str      # doc-name#n
    doc: str
    text: str


def chunk_by_heading(path: Path) -> list[Chunk]:
    """One chunk per '## ' section, each prefixed with the doc title so it stands on its own."""
    text = path.read_text()
    title = text.splitlines()[0].lstrip("# ").strip()
    parts = [p for p in re.split(r"\n(?=## )", text) if p.strip() and p.strip() != text.splitlines()[0].strip()]
    if not parts:
        parts = [text]
    return [Chunk(f"{path.stem}#{i}", path.stem, f"{title}\n{p.strip()}") for i, p in enumerate(parts)]


def chunk_by_words(path: Path, size: int = 40) -> list[Chunk]:
    """Fixed windows of `size` words, no overlap. The naive baseline to compare against."""
    words = path.read_text().split()
    return [Chunk(f"{path.stem}#{i}", path.stem, " ".join(words[s:s + size]))
            for i, s in enumerate(range(0, len(words), size))]


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.toks = [tokens(c.text) for c in chunks]
        self.avg = sum(map(len, self.toks)) / max(1, len(self.toks))
        df = Counter(t for ts in self.toks for t in set(ts))
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[float, Chunk]]:
        q = tokens(query)
        scored = []
        for ts, chunk in zip(self.toks, self.chunks):
            tf = Counter(ts)
            s = sum(self.idf.get(t, 0) * tf[t] * (self.k1 + 1) /
                    (tf[t] + self.k1 * (1 - self.b + self.b * len(ts) / self.avg)) for t in q if t in tf)
            if s > 0:
                scored.append((s, chunk))
        return sorted(scored, key=lambda x: -x[0])[:k]


def build(strategy: str = "heading", size: int = 40, quarantine: bool = False) -> BM25:
    """Index the docs. With quarantine=True, chunks that trip the Project 1 tripwire are left out
    and listed in index.quarantined for a human to read."""
    chunks = []
    for p in sorted(DOCS.glob("*.md")):
        chunks += chunk_by_heading(p) if strategy == "heading" else chunk_by_words(p, size)
    held = []
    if quarantine:
        from p1_log_triage.tripwire import scan
        held = [(c.id, scan(c.text)) for c in chunks if scan(c.text)]
        chunks = [c for c in chunks if not scan(c.text)]
    index = BM25(chunks)
    index.quarantined = held
    return index
