import json
import time
import numpy as np
import pandas as pd
from app.rag.embeddings import embed_dense_one
from app.rag.sparse import embed_sparse
from app.rag.store import query
from app.config import settings

def load_golden(path: str = "eval/golden_set.jsonl") -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def evaluate(
    golden_path: str = "eval/golden_set.jsonl",
    tenant_id: str | None = None,
    hybrid: bool | None = None,
    top_k: int = 5,
) -> pd.DataFrame:
    tenant_id = tenant_id or settings.default_tenant
    questions = load_golden(golden_path)
    rows = []

    for q in questions:
        dense = embed_dense_one(q["question"])
        sparse = embed_sparse([q["question"]])[0] if hybrid else None

        t0 = time.perf_counter()
        points = query(dense, sparse, top_k=top_k, tenant_id=tenant_id, hybrid=hybrid)
        latency_ms = (time.perf_counter() - t0) * 1000

        texts = [(p.payload or {}).get("text", "") for p in points]
        exp = q["expected_substring"]

        exp_lower = exp.lower()

        def hit_at(k: int) -> bool:
            return any(exp_lower in t.lower() for t in texts[:k])

        rows.append({
            "question": q["question"],
            "hit@1": hit_at(1),
            "hit@3": hit_at(3),
            "hit@5": hit_at(5),
            "latency_ms": latency_ms,
            "top1_score": points[0].score if points else None,
        })

    return pd.DataFrame(rows)

def summarize(df: pd.DataFrame) -> pd.DataFrame:
    lat = np.asarray(df["latency_ms"].values, dtype=np.float64)
    summary = {
        "recall@1": df["hit@1"].mean(),
        "recall@3": df["hit@3"].mean(),
        "recall@5": df["hit@5"].mean(),
        "latency_median_ms": float(np.median(lat)),
        "latency_p95_ms": float(np.percentile(lat, 95)),
        "n_questions": len(df),
    }
    return pd.DataFrame([summary])

if __name__ == "__main__":
    for hybrid in (False, True):
        df = evaluate(hybrid=hybrid)
        summary = summarize(df)
        print(f"\n=== hybrid={hybrid} ===")
        print(summary.to_markdown(index=False))
        df.to_csv(f"eval_report_hybrid={hybrid}.csv", index=False)