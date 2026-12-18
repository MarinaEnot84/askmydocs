"""
Создаёт 2-3 коллекции с разной квантизацией, заливает docs/sample.md,
прогоняет golden set, печатает сравнительную таблицу и удаляет коллекции.

Запуск:
    python -m eval.compare_quantization
"""
import json
import time
import numpy as np
import pandas as pd
from app.rag.chunking import chunk_text
from app.rag.embeddings import embed_dense
from app.rag.sparse import embed_sparse
from app.rag.store import (
    get_client,
    ensure_collection,
    upsert_chunks,
    query,
)
from app.config import settings
from app.rag.chunking import chunk_text as _ct
from pathlib import Path

def _load_golden(path="eval/golden_set.jsonl"):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

def _ingest_sample(collection: str, sample_path: str):
    text = Path(sample_path).read_text(encoding="utf-8")
    chunks = _ct(text, settings.chunk_size, settings.chunk_overlap)
    dense = embed_dense(chunks)
    sparse = embed_sparse(chunks)
    ids = [f"cmp-{i}" for i in range(len(chunks))]
    metas = [{"source": sample_path, "chunk": i, "text": chunks[i], "tenant_id": "cmp"} for i in range(len(chunks))]
    upsert_chunks(dense, sparse, metas, ids, collection=collection)

def _eval_collection(collection: str, golden: list[dict], hybrid: bool) -> dict:
    latencies = []
    hits = {1: [], 3: [], 5: []}
    for q in golden:
        dense = embed_dense([q["question"]])[0]
        sparse = embed_sparse([q["question"]])[0]
        t0 = time.perf_counter()
        pts = query(dense, sparse, top_k=5, tenant_id="cmp", hybrid=hybrid, collection=collection)
        latencies.append((time.perf_counter() - t0) * 1000)
        texts = [(p.payload or {}).get("text", "") for p in pts]
        exp = q["expected_substring"]
        for k in (1, 3, 5):
            hits[k].append(any(exp in t for t in texts[:k]))
    lat = np.asarray(latencies, dtype=np.float64)
    return {
        "recall@1": float(np.mean(hits[1])),
        "recall@3": float(np.mean(hits[3])),
        "recall@5": float(np.mean(hits[5])),
        "latency_median_ms": float(np.median(lat)),
        "latency_p95_ms": float(np.percentile(lat, 95)),
    }

def main():
    sample = "docs/sample.md"
    golden = _load_golden()
    variants = [("none", "docs_cmp_none"), ("scalar", "docs_cmp_scalar"), ("binary", "docs_cmp_binary")]

    client = get_client()
    existing = {c.name for c in client.get_collections().collections}

    for quant, coll in variants:
        if coll in existing:
            client.delete_collection(collection_name=coll)
        ensure_collection(collection=coll, quantization=quant)
        _ingest_sample(coll, sample)

    rows = []
    for quant, coll in variants:
        for hybrid in (False, True):
            r = _eval_collection(coll, golden, hybrid=hybrid)
            r.update({"quantization": quant, "hybrid": hybrid})
            rows.append(r)

    df = pd.DataFrame(rows)[
        ["quantization", "hybrid", "recall@1", "recall@3", "recall@5", "latency_median_ms", "latency_p95_ms"]
    ]
    print(df.to_markdown(index=False))
    df.to_csv("eval_compare_quantization.csv", index=False)

    for _, coll in variants:
        try:
            client.delete_collection(collection_name=coll)
        except Exception:
            pass

if __name__ == "__main__":
    main()