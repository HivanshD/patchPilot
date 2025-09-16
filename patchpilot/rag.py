import os, glob
from typing import List, Tuple
from sentence_transformers import SentenceTransformer, util

def load_corpus(style_paths: List[str]) -> Tuple[List[str], List[str]]:
    docs, sources = [], []
    for p in style_paths:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                txt = f.read()
            # split by lines/sections
            chunks = [c.strip() for c in txt.split("\n- ") if c.strip()]
            for c in chunks:
                docs.append(c)
                sources.append(p)
    return docs, sources

class RAG:
    def __init__(self, style_paths: List[str]):
        self.docs, self.srcs = load_corpus(style_paths)
        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self.emb = self.model.encode(self.docs, convert_to_tensor=True) if self.docs else None

    def query(self, text: str, k: int = 3) -> List[Tuple[str,str,float]]:
        if not self.docs:
            return []
        q = self.model.encode(text, convert_to_tensor=True)
        hits = util.semantic_search(q, self.emb, top_k=k)[0]
        out = []
        for h in hits:
            idx = h["corpus_id"]
            out.append((self.docs[idx], self.srcs[idx], float(h["score"])))
        return out
