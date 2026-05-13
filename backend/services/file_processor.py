from langchain_community.document_loaders import PyPDFLoader, TextLoader
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
import os

def load_document(file_path: str, file_type: str) -> list[Document]:
    """
    加载文档
    支持 PDF 和 TXT 格式
    """
    if file_type == "pdf":
        loader = PyPDFLoader(file_path)
    elif file_type == "txt":
        loader = TextLoader(file_path, encoding="utf-8")
    else:
        raise ValueError(f"Unsupported file type: {file_type}")
    return loader.load()

def split_documents(documents: list[Document]) -> list[Document]:
    """
    将文档分割成小块
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        add_start_index=True,
    )
    return text_splitter.split_documents(documents)

def process_file(file_path: str, file_type: str) -> list[Document]:
    """
    处理文件：加载并分割文档
    """
    documents = load_document(file_path, file_type)
    chunked_documents = split_documents(documents)
    return chunked_documents
