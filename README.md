# 文献 RAG 智能问答系统

这是一个基于大语言模型（LLM）和向量数据库的 RAG（Retrieval-Augmented Generation）文献问答系统。用户可以上传 PDF 或 TXT 文献，构建个性化知识库，并针对文献内容进行智能对话。

## 🌟 项目核心功能

- **多知识库管理**：支持创建、删除多个独立的知识库集合。
- **批量文献处理**：支持 PDF 和 TXT 文件的批量上传、解析及向量化存储。
- **智能文献问答**：基于语义检索（MMR 算法）获取相关片段，结合大模型生成专业回答。
- **文献级统计与操作**：实时显示知识库内的文档篇数，支持查看及删除单个文件。
- **流式响应**：对话过程支持流式输出（Streaming），提供类似 ChatGPT 的交互体验。

## 🛠️ 技术栈

### 后端 (Python)
- **FastAPI**: 高性能 Web 框架。
- **LangChain**: 用于构建 LLM 链和处理 RAG 流程。
- **ChromaDB**: 轻量级向量数据库，用于存储文档嵌入（Embeddings）。
- **DashScope (通义千问)**: 提供 LLM（qwen-max）和 Embedding（text-embedding-v2）服务。
- **PyMuPDF (fitz)**: 高效的 PDF 解析工具。

### 前端 (Vue)
- **Vue 3 (Composition API)**: 响应式前端框架。
- **Element Plus**: 现代化的 UI 组件库。
- **Axios**: 处理 API 请求。
- **Marked**: 解析并渲染 AI 生成的 Markdown 内容。

## 📁 目录结构说明

```text
文献RAG系统/
├── backend/                # 后端核心代码
│   ├── database/           # 数据库模块
│   │   └── vector_store.py # ChromaDB 封装、向量检索逻辑、集合管理
│   ├── routes/             # 路由层 (API 接口)
│   │   ├── chat.py         # 智能对话相关接口
│   │   └── knowledge.py    # 知识库管理、文件上传接口
│   ├── services/           # 服务层 (业务逻辑)
│   │   ├── rag_engine.py   # RAG 核心引擎：召回、Prompt 构建、大模型调用
│   │   └── file_processor.py # 文档解析与切片逻辑
│   ├── main.py             # 后端入口，配置静态资源挂载和 CORS
│   └── config.py           # 配置管理（API Keys、模型选择等）
├── vue_frontend/           # 前端代码
│   └── index.html          # 单页面应用：包含 Vue 逻辑、Element Plus 组件及样式
├── chroma_db/              # 持久化存储向量数据（自动生成）
├── uploaded_files/         # 上传过程中的临时文件存储（自动生成）
├── .env                    # 环境变量：存放 API Key 等敏感信息
└── requirements.txt        # 项目依赖包列表
```

## 🔌 核心 API 接口说明

### 1. 知识库管理 (Knowledge API)
- `GET /api/knowledge/collections`: 获取所有知识库及其文档数量。
- `POST /api/knowledge/create`: 创建一个新的空知识库。
- `POST /api/knowledge/upload`: 上传文件并向量化（使用 `Form` 接收集合名称）。
- `GET /api/knowledge/collections/{name}/documents`: 查看特定知识库内的文件列表。
- `DELETE /api/knowledge/collections/{name}/documents/{filename}`: 删除库中特定文件。

### 2. 智能对话 (Chat API)
- `POST /api/chat/relevant_docs`: 根据问题检索知识库中的相关文献片段。
- `POST /api/chat/stream_chat`: 流式问答接口，返回 LLM 生成的实时回答。

## 🚀 快速开始

1. **环境准备**：
   确保已安装 Python 3.9+。

2. **配置 API Key**：
   在 `.env` 文件中填写你的 `DASHSCOPE_API_KEY`。

3. **启动后端**：
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```

4. **访问系统**：
   打开浏览器访问 `http://localhost:8000/app/`。

