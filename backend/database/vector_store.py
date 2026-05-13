import chromadb
import base64
import os

from backend.config import OPENAI_API_KEY, DASHSCOPE_API_KEY, LLM_MODEL_PROVIDER

client = chromadb.PersistentClient(path="./chroma_db")

def _get_safe_name(name: str) -> str:
    safe_name = base64.urlsafe_b64encode(name.encode('utf-8')).decode('utf-8').replace('=', '').replace('-', '_')
    if not safe_name[0].isalpha():
        safe_name = "col" + safe_name
    return safe_name[:63]

def get_embedding_model():
    if LLM_MODEL_PROVIDER == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)
    elif LLM_MODEL_PROVIDER == "dashscope":
        try:
            from langchain_dashscope import DashScopeEmbeddings
        except:
            from langchain_community.embeddings import DashScopeEmbeddings
        return DashScopeEmbeddings(model="text-embedding-v2", dashscope_api_key=DASHSCOPE_API_KEY)
    else:
        raise ValueError(f"Unsupported LLM_MODEL_PROVIDER: {LLM_MODEL_PROVIDER}")

def get_vector_store_collection(collection_name: str):
    safe_name = _get_safe_name(collection_name)
    return client.get_or_create_collection(
        name=safe_name,
        metadata={"hnsw:space": "cosine", "display_name": collection_name}
    )

def get_langchain_chroma(collection_name: str):
    try:
        from langchain_chroma import Chroma as LCChroma
    except ImportError:
        from langchain_community.vectorstores import Chroma as LCChroma

    get_vector_store_collection(collection_name)
    safe_name = _get_safe_name(collection_name)
    return LCChroma(
        client=client,
        collection_name=safe_name,
        embedding_function=get_embedding_model(),
    )

def list_all_collections():
    collections = client.list_collections()
    result = []
    for c in collections:
        meta = c.metadata or {}
        display_name = meta.get("display_name", c.name)
        
        # 获取该集合下的唯一文档数量
        try:
            data = c.get(include=['metadatas'])
            sources = set()
            if data and data.get("metadatas"):
                for m in data["metadatas"]:
                    if m and m.get("source"):
                        sources.add(os.path.basename(m.get("source")))
            doc_count = len(sources)
        except:
            doc_count = 0

        result.append({
            "name": display_name,
            "internal_name": c.name,
            "doc_count": doc_count
        })
    return result

def delete_collection_by_name(collection_name: str):
    safe_name = _get_safe_name(collection_name)
    try:
        client.delete_collection(name=safe_name)
    except:
        pass

def get_collection_stats(collection_name: str):
    safe_name = _get_safe_name(collection_name)
    try:
        col = client.get_collection(name=safe_name)
        return {"count": col.count(), "name": collection_name}
    except:
        return {"count": 0, "name": collection_name}

def get_documents_in_collection(collection_name: str):
    from langchain_core.documents import Document
    try:
        vectorstore = get_langchain_chroma(collection_name)
        data = vectorstore.get()
        if not data or not data.get("metadatas"):
            return []
        sources = {}
        for meta in data["metadatas"]:
            source = meta.get("source", "未知")
            if source not in sources:
                sources[source] = 0
            sources[source] += 1
        return [{"name": os.path.basename(k), "chunks": v, "source": k} for k, v in sources.items()]
    except Exception as e:
        print(f"获取文档列表失败: {e}")
        return []

def delete_document_from_collection(collection_name: str, file_name: str):
    try:
        vectorstore = get_langchain_chroma(collection_name)
        data = vectorstore.get()
        if not data or not data.get("metadatas"):
            return False
        ids_to_delete = []
        for i, meta in enumerate(data["metadatas"]):
            if os.path.basename(meta.get("source", "")) == file_name:
                ids_to_delete.append(data["ids"][i])
        if ids_to_delete:
            vectorstore.delete(ids=ids_to_delete)
            return True
        return False
    except Exception as e:
        print(f"删除文档失败: {e}")
        return False
