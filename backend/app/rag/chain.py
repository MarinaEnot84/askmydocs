from openai import AsyncOpenAI
from app.config import settings
from app.rag.embeddings import embed_dense_one
from app.rag.sparse import embed_sparse
from app.rag.store import query

SYSTEM_PROMPT = """Ты — ассистент по документации. Отвечай ТОЛЬКО на основе предоставленного контекста.
Если в контексте нет ответа — скажи «В документации нет ответа на этот вопрос».
Ссылайся на источники в формате [1], [2]."""

def build_context(points) -> tuple[str, list[dict]]:
    parts, sources = [], []
    for i, p in enumerate(points, start=1):
        payload = p.payload or {}
        text = payload.get("text", "")
        parts.append(
            f"[{i}] source={payload.get('source')} chunk={payload.get('chunk')}\n{text}"
        )
        sources.append({
            "id": i,
            "source": payload.get("source"),
            "chunk": payload.get("chunk"),
            "score": p.score,
            "text": text,
        })
    return "\n\n---\n\n".join(parts), sources

async def stream_answer(
    question: str,
    top_k: int | None = None,
    history: list[dict] | None = None,
    tenant_id: str | None = None,
    hybrid: bool | None = None,
):
    top_k = top_k or settings.top_k
    tenant_id = tenant_id or settings.default_tenant

    dense = embed_dense_one(question)
    sparse = embed_sparse([question])[0]

    points = query(dense, sparse, top_k=top_k, tenant_id=tenant_id, hybrid=hybrid)
    context, sources = build_context(points)

    client = AsyncOpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *[m for m in (history or []) if m.get("role") in ("user", "assistant")][-6:],
        {"role": "user", "content": f"Контекст:\n{context}\n\nВопрос: {question}"},
    ]
    stream = await client.chat.completions.create(
        model=settings.llm_model, messages=messages, stream=True, temperature=0.2,
    )
    async for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield {"type": "delta", "value": delta}
    yield {"type": "sources", "value": sources}