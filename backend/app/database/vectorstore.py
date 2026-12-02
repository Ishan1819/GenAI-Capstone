import chromadb
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2, SentenceTransformerEmbeddingFunction

from app.core import config

_collection = None
_ef = None


def _embedding_fn():
    """all-MiniLM-L6-v2 (384-d). Sentence-Transformers when installed (local development, report Table 3.2); otherwise
    the identical model exported to ONNX, which needs no PyTorch and fits in a serverless function (deployment).
    Both give the same vectors (cosine similarity 1.000), so one knowledge base serves either backend."""
    global _ef
    if _ef is None:
        if config.EMBED_BACKEND != "onnx":
            try:
                import sentence_transformers  # noqa: F401

                _ef = SentenceTransformerEmbeddingFunction(model_name=config.EMBED_MODEL)
            except ImportError:
                if config.EMBED_BACKEND == "sentence-transformers":
                    raise
        if _ef is None:
            local = config.ONNX_MODEL_DIR
            if (local / "onnx" / "model.onnx").exists():  # bundled model: no download on cold start
                _ef = type("BundledMiniLM", (ONNXMiniLM_L6_V2,), {"DOWNLOAD_PATH": local})()
            else:
                _ef = ONNXMiniLM_L6_V2()
    return _ef


def collection():
    global _collection
    if _collection is None:
        config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        # No embedding function is stored with the collection: vectors are computed here and passed in explicitly,
        # so the same knowledge base works with either embedding backend.
        _collection = client.get_or_create_collection(
            "isdic_kb", embedding_function=None, metadata={"hnsw:space": "cosine"}
        )
    return _collection


def embed(texts: list[str]) -> list[list[float]]:
    return [list(map(float, v)) for v in _embedding_fn()(texts)]


def upsert_chunks(chunks: list[dict], batch: int = 64) -> None:
    col = collection()
    for i in range(0, len(chunks), batch):
        part = chunks[i : i + batch]
        col.upsert(
            ids=[c["id"] for c in part],
            documents=[c["text"] for c in part],
            embeddings=embed([c["text"] for c in part]),
            metadatas=[c["metadata"] for c in part],
        )


def delete_where(where: dict) -> None:
    collection().delete(where=where)


def search(query: str, k: int = 6, where: dict | None = None) -> list[dict]:
    col = collection()
    if col.count() == 0:
        return []
    res = col.query(query_embeddings=embed([query]), n_results=min(k, col.count()), where=where)
    return [
        {"id": i, "text": d, "metadata": m, "distance": dist}
        for i, d, m, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]


def get_by_ids(ids: list[str]) -> list[dict]:
    if not ids:
        return []
    res = collection().get(ids=ids)
    return [{"id": i, "text": d, "metadata": m} for i, d, m in zip(res["ids"], res["documents"], res["metadatas"])]


def get_where(where: dict) -> list[dict]:
    res = collection().get(where=where)
    return [{"id": i, "text": d, "metadata": m} for i, d, m in zip(res["ids"], res["documents"], res["metadatas"])]


def sample_chunks(n: int, seed: int | None = None) -> list[dict]:
    """Random chunks; a fixed seed gives the same sample every run (reproducible evaluation sets)."""
    import random

    res = collection().get()
    rows = sorted(zip(res["ids"], res["documents"], res["metadatas"]), key=lambda r: r[0])
    random.Random(seed).shuffle(rows)
    return [{"id": i, "text": d, "metadata": m} for i, d, m in rows[:n]]
