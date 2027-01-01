"""Core RAG: chunking, BM25 lexical index, extractive cited answers.

Python standard library only. No embeddings, no LLM call, no network.
The answer is copied from the retrieved chunk, so it cannot invent facts
that are not in the documents; weak matches are refused instead.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

STOPWORDS = {
    # English
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "what",
    "which", "who", "when", "where", "why", "how", "do", "does", "did",
    "can", "could", "i", "you", "we", "they", "it", "its", "this", "that",
    "of", "for", "to", "in", "on", "at", "by", "with", "from", "and", "or",
    "if", "any", "per", "me", "my", "your", "our", "there", "about",
    # Indonesian
    "apa", "apakah", "yang", "di", "ke", "dari", "dan", "atau", "untuk",
    "berapa", "bagaimana", "kapan", "dimana", "siapa", "ini", "itu", "ada",
    "saya", "kami", "kita", "anda", "mau", "ingin", "bisa", "dapat",
    "tidak", "belum", "sudah", "akan", "juga", "saja", "lagi", "pakai",
    "seperti", "dalam", "pada", "oleh", "saat", "jika", "kalau", "tolong",
    "mohon", "atas", "bawah", "setiap", "cara", "supaya", "agar", "kak",
}

TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]?")

REFUSAL = "That is not in the documents I was given, so I will not guess."

# Refuse when the best BM25 score is tiny OR when most content words in the
# question never appear in the corpus at all.
MIN_SCORE = 1.2
MIN_COVERAGE = 0.34
# Refuse when 3+ content words (after synonym expansion) are unknown to the
# corpus: the question is probably about a concept the documents never
# mention (warranty, student discount, installments...), even if it also
# names a real product. Legit paraphrases rarely carry that many unknowns.
MAX_UNKNOWN = 2
# Synonym matches count less than the words the user actually typed, so
# expansion helps recall without wrecking the ranking.
SYNONYM_WEIGHT = 0.45

# Words whose affixes are part of the root; stripping them would collide
# with unrelated words (beras=rice, dinding=wall, dingin=cold, berita=news).
_STEM_EXCEPTIONS = {"beras", "berita", "beruang", "dinding", "dingin",
                    "terima", "terang", "dengan", "bulan", "jalan"}


def _undouble(base: str) -> str:
    if len(base) >= 3 and base[-1] == base[-2] and base[-1] not in "aeious":
        return base[:-1]
    return base


def _stem(token: str) -> str:
    """Light Indonesian + English stemming.

    Conservative on purpose: only affixes that rarely change meaning, with
    minimum stem lengths, so different words do not collide (close/closet,
    price/pride, beras stays beras). The same stemmer runs on documents,
    questions, and the synonym dictionary, so forms only need to agree
    with each other, not with a dictionary root.
    """
    if any(ch.isdigit() for ch in token) or token in _STEM_EXCEPTIONS:
        return token
    # Indonesian suffixes: harganya->harga, pesanan->pesan, kembalikan->kembali
    for suf in ("nya", "kan", "an"):
        if token.endswith(suf) and len(token) - len(suf) >= 4:
            token = token[: -len(suf)]
            break
    # Indonesian ber- prefix on long words only: berbelanja->belanja.
    # di- is NOT stripped: it collides with English words (diagonal,
    # discount, digital). Passive di- forms (dikirim, dicuci, diretur)
    # are covered as whole forms in the synonym dictionary instead.
    if len(token) >= 9 and token.startswith("ber"):
        token = token[3:]
    # English suffixes
    if len(token) > 4 and token.endswith("ies"):
        token = token[:-3] + "y"          # deliveries -> delivery
    elif len(token) > 6 and token.endswith("ing"):
        token = _undouble(token[:-3])     # shipping -> ship, washing -> wash
    elif len(token) > 5 and token.endswith("ed"):
        token = _undouble(token[:-2])     # shipped -> ship, returned -> return
    elif len(token) > 4 and token.endswith(("ses", "xes", "ches", "shes")):
        token = token[:-2]                # watches -> watch
    elif len(token) > 4 and token.endswith("es"):
        token = token[:-1]                # sizes -> size, prices -> price
    elif len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
        token = token[:-1]                # orders -> order
    if len(token) > 4 and token.endswith("e") and not token.endswith("ee"):
        token = token[:-1]                # close -> clos, price -> pric
    return token


def _load_synonyms() -> dict[str, set[str]]:
    """Load synonym groups from synonyms.json next to this file.

    Clients can edit that JSON (add words/groups) without touching code.
    Returns stem -> set of synonymous stems.
    """
    path = Path(__file__).with_name("synonyms.json")
    try:
        groups = json.loads(path.read_text(encoding="utf-8"))["groups"]
    except (OSError, ValueError, KeyError):
        return {}
    mapping: dict[str, set[str]] = {}
    for group in groups:
        stems = {_stem(w.lower()) for w in group if " " not in w}
        for stem in stems:
            mapping.setdefault(stem, set()).update(stems - {stem})
    return mapping


SYNONYMS = _load_synonyms()


def expand_query(q_tokens: list[str]) -> dict[str, float]:
    """Original terms weigh 1.0; their synonyms weigh SYNONYM_WEIGHT."""
    weights: dict[str, float] = {}
    for term in q_tokens:
        weights[term] = 1.0
    for term in q_tokens:
        for syn in SYNONYMS.get(term, ()):
            if weights.get(syn, 0.0) < SYNONYM_WEIGHT:
                weights[syn] = SYNONYM_WEIGHT
    return weights


def tokenize(text: str) -> list[str]:
    return [_stem(t) for t in TOKEN_RE.findall(text.lower())
            if t not in STOPWORDS]


def _split_long(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    parts, start = [], 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            cut = text.rfind(" ", start + max_chars // 2, end)
            if cut > start:
                end = cut
        parts.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [p for p in parts if p]


def chunk_document(source: str, text: str, max_chars: int = 700,
                   overlap: int = 140,
                   default_section: str | None = None) -> list[dict]:
    """Split markdown/text into section-aware chunks with overlap."""
    sections: list[tuple[str, list[str]]] = []
    title = default_section or Path(source).stem.replace(
        "-", " ").replace("_", " ").title()
    current_title, buf = title, []
    for line in text.splitlines():
        m = HEADING_RE.match(line)
        if m:
            if buf:
                sections.append((current_title, buf))
            current_title, buf = m.group(2).strip(), []
        else:
            buf.append(line)
    if buf:
        sections.append((current_title, buf))

    chunks = []
    for section, lines in sections:
        body = "\n".join(lines).strip()
        if not body:
            continue
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        merged: list[str] = []
        for para in paragraphs:
            if merged and len(merged[-1]) + len(para) + 2 <= max_chars:
                merged[-1] = merged[-1] + "\n\n" + para
            else:
                merged.append(para)
        for piece in merged:
            for sub in _split_long(piece, max_chars, overlap):
                chunks.append({
                    "id": f"{source}#{len(chunks)}",
                    "source": source,
                    "section": section,
                    "text": sub,
                })
    return chunks


class Index:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.doc_tokens = [tokenize(c["section"] + " " + c["text"]) for c in chunks]
        self.doc_len = [len(t) for t in self.doc_tokens]
        self.avgdl = (sum(self.doc_len) / len(self.doc_len)) if chunks else 0.0
        df: Counter = Counter()
        for toks in self.doc_tokens:
            df.update(set(toks))
        self.df = dict(df)
        self.vocab = set(self.df)

    @classmethod
    def build(cls, paths: list[Path]) -> "Index":
        from .pdf import extract_pdf_pages  # local: avoids import cycle cost
        chunks: list[dict] = []
        for path in sorted(paths):
            if path.suffix.lower() == ".pdf":
                for page_no, page_text in enumerate(
                        extract_pdf_pages(path), 1):
                    chunks.extend(chunk_document(
                        path.name, page_text,
                        default_section=f"page {page_no}"))
            else:
                text = path.read_text(encoding="utf-8")
                chunks.extend(chunk_document(path.name, text))
        for i, chunk in enumerate(chunks):  # unique ids across pages/docs
            chunk["id"] = f"{chunk['source']}#{i}"
        return cls(chunks)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(
            {"version": 1, "chunks": self.chunks}, ensure_ascii=False, indent=1),
            encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Index":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(data["chunks"])

    def search(self, query: str, top_k: int = 3) -> list[tuple[float, dict]]:
        q_tokens = tokenize(query)
        if not q_tokens or not self.chunks:
            return []
        n = len(self.chunks)
        scores: dict[int, float] = {}
        for term, weight in expand_query(q_tokens).items():
            df = self.df.get(term, 0)
            if not df:
                continue
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            for i, toks in enumerate(self.doc_tokens):
                tf = toks.count(term)
                if not tf:
                    continue
                denom = tf + 1.5 * (0.25 + 0.75 * self.doc_len[i] / (self.avgdl or 1))
                scores[i] = scores.get(i, 0.0) + weight * idf * (tf * 2.5) / denom
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])[:top_k]
        return [(score, self.chunks[i]) for i, score in ranked]

    def ask(self, question: str, top_k: int = 3) -> dict:
        q_tokens = tokenize(question)
        results = self.search(question, top_k=top_k)
        if not q_tokens or not results:
            return self._refuse(0.0)
        # A question word counts as covered when it or any of its synonyms
        # appears in the corpus (harga is covered by price/cost, etc.).
        unknown = [t for t in set(q_tokens)
                   if t not in self.vocab
                   and not (SYNONYMS.get(t, set()) & self.vocab)]
        coverage = 1 - len(unknown) / len(set(q_tokens))
        best_score = results[0][0]
        if (best_score < MIN_SCORE or coverage < MIN_COVERAGE
                or len(unknown) > MAX_UNKNOWN):
            return self._refuse(round(best_score, 3))

        q_weights = expand_query(q_tokens)
        sentences: list[str] = []
        citations: list[str] = []
        for score, chunk in results:
            if score < max(MIN_SCORE, 0.55 * best_score) or len(sentences) >= 2:
                continue
            picked = self._best_sentence(chunk["text"], q_weights)
            if picked and picked not in sentences:
                sentences.append(picked)
                cite = f"[{chunk['source']} §{chunk['section']}]"
                if cite not in citations:
                    citations.append(cite)
        if not sentences:
            return self._refuse(round(best_score, 3))
        answer = " ".join(
            f"{s} {citations[min(i, len(citations) - 1)]}"
            for i, s in enumerate(sentences))
        return {
            "answer": answer,
            "citations": citations,
            "refused": False,
            "score": round(best_score, 3),
            "coverage": round(coverage, 3),
        }

    @staticmethod
    def _best_sentence(text: str, q_weights: dict[str, float]) -> str | None:
        best, best_hits = None, 0.0
        # Sentence-split per line so PDF headings/titles on their own line
        # do not merge into the following sentence.
        candidates = []
        for line in text.splitlines():
            flat = re.sub(r"\s+", " ", line.replace("#", " ")).strip()
            candidates.extend(SENTENCE_RE.findall(flat))
        for raw in candidates:
            sent = raw.strip(" -*")
            if len(sent) < 15:
                continue
            hits = sum(q_weights[t] for t in set(tokenize(sent))
                       if t in q_weights)
            if set(q_weights) & {"cost", "pric", "much", "many", "rupiah",
                                 "harga"} \
                    and any(ch.isdigit() for ch in sent):
                # Price questions want the sentence with the number, even
                # when a descriptive sentence shares more question words.
                hits += 2.5
            if set(q_weights) & {"ukur", "size", "siz"} and (
                    "size" in sent.lower()
                    or re.search(r"\b(S|M|L|XL|XXL)\b", sent)):
                hits += 2.5  # size questions want the sentence listing sizes
            if hits > best_hits:
                best, best_hits = sent, hits
        return best if best_hits else None

    @staticmethod
    def _refuse(score: float) -> dict:
        return {"answer": REFUSAL, "citations": [], "refused": True,
                "score": score, "coverage": 0.0}
