import asyncio
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from openai import AsyncOpenAI
from app.config import settings
from app.memory import (
    append_message, build_history, maybe_summarize,
)
from app.rag.history_store import add_history_message
from app.rag.chain import stream_answer
from app.rag.ingest import ingest_dir

router = APIRouter()


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    session_id: str = "default"
    tenant_id: str = settings.default_tenant
    hybrid: bool = settings.hybrid


async def _summarize_llm(prompt: str) -> str:
    client = AsyncOpenAI(base_url=settings.llm_base_url, api_key=settings.llm_api_key)
    resp = await client.chat.completions.create(
        model=settings.llm_model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return resp.choices[0].message.content or ""


@router.post("/chat")
async def chat(req: ChatRequest):
    async def gen():
        try:
            append_message(req.session_id, "user", req.question)
            add_history_message(req.session_id, "user", req.question)

            history = build_history(
                req.session_id,
                window=settings.memory_window,
                query=req.question,
                use_retrieval=settings.history_retrieval,
            )
            history_for_llm = [
                m for m in history
                if not (m["role"] == "user" and m["content"] == req.question)
            ]

            full_answer = ""
            async for item in stream_answer(
                req.question,
                history=history_for_llm,
                tenant_id=req.tenant_id,
                hybrid=req.hybrid,
            ):
                if item["type"] == "sources":
                    yield f"event: sources\ndata: {json.dumps(item['value'], ensure_ascii=False)}\n\n"
                else:
                    delta = item["value"]
                    full_answer += delta
                    yield f"data: {json.dumps({'delta': delta}, ensure_ascii=False)}\n\n"

            if full_answer.strip():
                append_message(req.session_id, "assistant", full_answer)
                add_history_message(req.session_id, "assistant", full_answer)

            yield "event: done\ndata: {}\n\n"

            if settings.memory_summarize:
                asyncio.create_task(maybe_summarize(req.session_id, _summarize_llm))
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.post("/ingest")
async def ingest(dir_path: str = "docs", tenant_id: str = settings.default_tenant):
    return {"chunks": ingest_dir(dir_path, tenant_id=tenant_id)}