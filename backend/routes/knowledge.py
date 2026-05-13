import os
import time
import traceback
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from pydantic import BaseModel

from backend.database.vector_store import (
    list_all_collections,
    delete_collection_by_name,
    get_collection_stats,
    get_documents_in_collection,
    delete_document_from_collection,
    get_langchain_chroma,
    get_vector_store_collection
)
from backend.services.file_processor import process_file

router = APIRouter()

UPLOAD_DIR = "uploaded_files"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class CreateKBRequest(BaseModel):
    name: str

@router.post("/create")
async def create_kb(request: CreateKBRequest):
    try:
        get_vector_store_collection(request.name)
        return {"message": f"知识库 '{request.name}' 创建成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建失败: {str(e)}")

@router.get("/collections")
async def get_collections():
    try:
        collections = list_all_collections()
        return collections
    except Exception as e:
        print(f"获取集合列表失败: {e}")
        return []

@router.get("/collections/{collection_name}/stats")
async def get_stats(collection_name: str):
    try:
        stats = get_collection_stats(collection_name)
        return stats
    except Exception as e:
        return {"count": 0, "name": collection_name}

@router.get("/collections/{collection_name}/documents")
async def get_docs(collection_name: str):
    try:
        docs = get_documents_in_collection(collection_name)
        return docs
    except Exception as e:
        print(f"获取文档列表失败: {e}")
        return []

@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    collection_name: str = Form("default_collection")
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="没有文件名")

    ext = file.filename.split(".")[-1].lower()
    if ext not in ["pdf", "txt"]:
        raise HTTPException(status_code=400, detail="仅支持 PDF 和 TXT 文件")

    temp_path = os.path.join(UPLOAD_DIR, file.filename)
    try:
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)

        print(f"[知识库] 开始处理文件: {file.filename} -> {collection_name}")
        chunks = process_file(temp_path, ext)
        print(f"[知识库] 文件分割完成，共 {len(chunks)} 个知识块")

        vectorstore = get_langchain_chroma(collection_name)
        batch_size = 25
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i + batch_size]
            print(f"[知识库] 正在处理第 {i//batch_size + 1} 批 ({len(batch)} 块)...")
            try:
                vectorstore.add_documents(batch)
            except Exception as batch_err:
                print(f"[知识库] 第 {i//batch_size + 1} 批失败，重试中...")
                time.sleep(1)
                vectorstore.add_documents(batch)

        print(f"[知识库] {file.filename} 上传成功")
        return {
            "message": f"文件 '{file.filename}' 上传成功",
            "filename": file.filename,
            "chunks": len(chunks),
            "collection": collection_name
        }
    except Exception as e:
        print(f"[知识库] 上传失败: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"处理文件失败: {str(e)}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@router.delete("/collections/{collection_name}")
async def delete_collection(collection_name: str):
    try:
        delete_collection_by_name(collection_name)
        return {"message": f"知识库 '{collection_name}' 已删除"}
    except Exception as e:
        print(f"删除知识库失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/collections/{collection_name}/documents/{file_name}")
async def delete_doc(collection_name: str, file_name: str):
    try:
        success = delete_document_from_collection(collection_name, file_name)
        if success:
            return {"message": f"文档 '{file_name}' 已从知识库中删除"}
        else:
            return {"message": f"未找到文档 '{file_name}'"}
    except Exception as e:
        print(f"删除文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
