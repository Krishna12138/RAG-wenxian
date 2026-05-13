import os
import traceback
from typing import List

from langchain_openai import ChatOpenAI
from langchain_core.documents import Document

from backend.config import OPENAI_API_KEY, DASHSCOPE_API_KEY, LLM_MODEL_PROVIDER
from backend.database.vector_store import get_langchain_chroma

def get_llm():
    if LLM_MODEL_PROVIDER == "openai":
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set")
        return ChatOpenAI(api_key=OPENAI_API_KEY, model="gpt-3.5-turbo", streaming=True)
    elif LLM_MODEL_PROVIDER == "dashscope":
        if not DASHSCOPE_API_KEY:
            raise ValueError("DASHSCOPE_API_KEY is not set")
        import dashscope
        dashscope.api_key = DASHSCOPE_API_KEY
        try:
            from langchain_community.chat_models import ChatTongyi
            return ChatTongyi(model_name="qwen-max", streaming=True)
        except Exception as e:
            print(f"[LLM] ChatTongyi failed: {e}")
            from langchain_dashscope import ChatDashScope
            return ChatDashScope(model="qwen-max", streaming=True)
    else:
        raise ValueError(f"Unsupported provider: {LLM_MODEL_PROVIDER}")

def retrieve_docs(question: str, collection_name: str, k: int = 4) -> List[Document]:
    try:
        print(f"[检索诊断] 正在检索集合: {collection_name}, 问题: {question}")
        vectorstore = get_langchain_chroma(collection_name)
        
        # 使用 MMR (Max Marginal Relevance) 搜索来减少重复并增加多样性
        # fetch_k 是先获取的候选数量，k 是最终返回的经过多样性筛选后的数量
        docs = vectorstore.max_marginal_relevance_search(question, k=k, fetch_k=20)
        
        print(f"[检索诊断] 成功召回 {len(docs)} 个片段 (已应用 MMR 多样性筛选)")
        for i, d in enumerate(docs):
            print(f"  - 片段 {i+1} 来源: {os.path.basename(d.metadata.get('source', ''))}")
        return docs
    except Exception as e:
        print(f"[RAG] retrieve_docs failed: {e}")
        return []

def build_prompt(context_docs: List[Document], question: str) -> str:
    if not context_docs:
        context = "没有找到相关的文献内容。"
    else:
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            source = os.path.basename(doc.metadata.get("source", "未知"))
            context_parts.append(f"[文献{i}] 来源: {source}\n{doc.page_content}")
        context = "\n\n".join(context_parts)

    prompt = f"""你是一个专业的文献问答助手。请根据以下检索到的文献内容回答用户的问题。
如果检索到的内容没有直接回答问题，请基于已有信息尽量回答，并说明哪些信息来自哪篇文献。
如果完全没有相关信息，请明确告知用户。

---参考文献---
{context}
---参考文献结束---

用户问题: {question}

请给出回答:"""
    return prompt

async def invoke_rag(question: str, collection_name: str):
    try:
        docs = retrieve_docs(question, collection_name, k=4)
        prompt = build_prompt(docs, question)
        llm = get_llm()
        messages = [{"role": "user", "content": prompt}]
        response = await llm.ainvoke(messages)
        answer = response.content if hasattr(response, 'content') else str(response)
        return answer, docs
    except Exception as e:
        print(f"[RAG] invoke_rag error: {e}")
        traceback.print_exc()
        return f"抱歉，处理问题时发生错误: {str(e)}", []

async def stream_rag(question: str, collection_name: str):
    try:
        docs = retrieve_docs(question, collection_name, k=4)
        prompt = build_prompt(docs, question)
        llm = get_llm()
        messages = [{"role": "user", "content": prompt}]

        yielded = False
        try:
            async for chunk in llm.astream(messages):
                content = chunk.content if hasattr(chunk, 'content') else str(chunk)
                if content:
                    yielded = True
                    yield content
        except Exception as stream_err:
            print(f"[RAG] stream interrupted: {stream_err}, falling back to sync")

        if not yielded:
            response = await llm.ainvoke(messages)
            answer = response.content if hasattr(response, 'content') else str(response)
            yield answer

    except Exception as e:
        print(f"[RAG] stream_rag error: {e}")
        traceback.print_exc()
        yield f"抱歉，处理问题时发生错误: {str(e)}"

def get_relevant_docs(question: str, collection_name: str, k: int = 4):
    docs = retrieve_docs(question, collection_name, k=k)
    return [
        {"content": doc.page_content, "source": os.path.basename(doc.metadata.get("source", "未知"))}
        for doc in docs
    ]
