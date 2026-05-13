from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import os
import warnings

warnings.filterwarnings("ignore", category=UserWarning, module="requests")

from backend.routes import chat, knowledge

app = FastAPI(title="文献RAG智能问答系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router, prefix="/api/chat", tags=["对话"])
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["知识库"])

vue_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "vue_frontend")
app.mount("/app", StaticFiles(directory=vue_dir, html=True), name="vue_frontend")

@app.get("/")
async def root():
    return RedirectResponse(url="/app/")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
