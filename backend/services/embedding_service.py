"""Embeddings: multilingual Sentence Transformers, with a dependency-free fallback."""
import hashlib, re
import numpy as np
import config

class Embedder:
    def __init__(self):
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(config.EMBEDDING_MODEL)
            self.name, self.threshold = "sentence-transformers", 0.35
        except Exception:
            self.model = None
            self.name, self.threshold = "hashing-fallback", 0.12

    def embed(self, texts):
        if self.model:
            return self.model.encode(list(texts), normalize_embeddings=True).tolist()
        out = []
        for t in texts:
            v = np.zeros(2048)
            for w in re.findall(r"[a-z0-9]+|[ఀ-౿]+", t.lower()):
                if w in {"the","a","an","is","are","of","to","for","i","do","what","how","and","or","in","my","can"}: continue
                grams = [w] + [w[i:i+4] for i in range(max(0, len(w)-3))]
                for g in grams:
                    v[int(hashlib.md5(g.encode()).hexdigest(), 16) % 2048] += 1
            v = np.sqrt(v); n = np.linalg.norm(v)
            out.append((v / n if n else v).tolist())
        return out

embedder = Embedder()
