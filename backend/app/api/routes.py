import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from app.rag.chain import stream_answer
from app.rag.ingest import ingest_dir
from app.config import settings

router = APIRouter()

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[dict] = []
    tenant_id: str = settings.default_tenant
    hybrid: bool = settings.hybrid

@router.post("/chat")
async def chat(req: ChatRequest):
    async def gen():
        try:
            async for item in stream_answer(
                req.question,
                history=req.history,
                tenant_id=req.tenant_id,
                hybrid=req.hybrid,
            ):
                if item["type"] == "sources":
                    yield f"event: sources\ndata: {json.dumps(item['value'], ensure_ascii=False)}\n\n"
                else:
                    yield f"data: {json.dumps({'delta': item['value']}, ensure_ascii=False)}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'error': str(e)}, ensure_ascii=False)}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")

@router.post("/ingest")
async def ingest(dir_path: str = "docs", tenant_id: str = settings.default_tenant):
    return {"chunks": ingest_dir(dir_path, tenant_id=tenant_id)}