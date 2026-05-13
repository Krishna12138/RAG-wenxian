from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.services.rag_engine import stream_rag, get_relevant_docs, invoke_rag

router = APIRouter()

class ChatRequest(BaseModel):
    question: str
    collection_name: str = "default_collection"

class RelevantDocsRequest(BaseModel):
    question: str
    collection_name: str = "default_collection"

@router.post("/chat")
async def chat(request: ChatRequest):
    try:
        answer, docs = await invoke_rag(request.question, request.collection_name)
        return {
            "answer": answer,
            "docs_count": len(docs)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/stream_chat")
async def stream_chat(request: ChatRequest):
    async def generate():
        async for chunk in stream_rag(request.question, request.collection_name):
            yield chunk
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"}
    )

@router.post("/relevant_docs")
async def relevant_docs(request: RelevantDocsRequest):
    try:
        docs = get_relevant_docs(request.question, request.collection_name)
        return {"docs": docs, "count": len(docs)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
