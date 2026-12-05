"""Vector store: ChromaDB when installed, otherwise a small JSON + numpy store with the same methods."""
import json, threading
import numpy as np
import config
from services.embedding_service import embedder

class ChromaStore:
    name = "chromadb"
    def __init__(self):
        import chromadb
        self.client = chromadb.PersistentClient(path=str(config.RUNTIME / "chroma"))
        self.coll_name = "schemes_" + embedder.name.replace("-", "_")
        self._open()
    def _open(self):
        self.c = self.client.get_or_create_collection(self.coll_name, metadata={"hnsw:space": "cosine"})
    def add(self, ids, texts, metas):
        self.c.upsert(ids=ids, documents=texts, metadatas=metas, embeddings=embedder.embed(texts))
    def delete(self, doc_id): self.c.delete(where={"doc_id": doc_id})
    def reset(self): self.client.delete_collection(self.coll_name); self._open()
    def count(self): return self.c.count()
    def search(self, query, k=5, scheme_ids=None):
        if not self.count(): return []
        where = {"scheme_id": {"$in": scheme_ids}} if scheme_ids else None
        r = self.c.query(query_embeddings=embedder.embed([query]), n_results=k, where=where)
        return [{"text": t, "meta": m, "score": round(1 - d, 3)}
                for t, m, d in zip(r["documents"][0], r["metadatas"][0], r["distances"][0])]

class LocalStore:
    name = "local-json-fallback"
    def __init__(self):
        self.path = config.RUNTIME / "vectors.json"; self.lock = threading.RLock()
        self.rows = json.loads(self.path.read_text()) if self.path.exists() else {}
    def _save(self): self.path.write_text(json.dumps(self.rows))
    def add(self, ids, texts, metas):
        with self.lock:
            for i, t, m, v in zip(ids, texts, metas, embedder.embed(texts)):
                self.rows[i] = {"text": t, "meta": m, "vec": v, "model": embedder.name}
            self._save()
    def delete(self, doc_id):
        with self.lock:
            self.rows = {k: v for k, v in self.rows.items() if v["meta"]["doc_id"] != doc_id}; self._save()
    def reset(self):
        with self.lock: self.rows = {}; self._save()
    def count(self): return len(self.rows)
    def search(self, query, k=5, scheme_ids=None):
        rows = [r for r in self.rows.values() if r["model"] == embedder.name and
                (not scheme_ids or r["meta"]["scheme_id"] in scheme_ids)]
        if not rows: return []
        sims = np.array([r["vec"] for r in rows]) @ np.array(embedder.embed([query])[0])
        return [{"text": rows[i]["text"], "meta": rows[i]["meta"], "score": round(float(sims[i]), 3)}
                for i in np.argsort(-sims)[:k]]

try: store = ChromaStore()
except Exception: store = LocalStore()
