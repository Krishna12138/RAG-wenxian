import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "").strip()
LLM_MODEL_PROVIDER = os.getenv("LLM_MODEL_PROVIDER", "openai").strip().lower()

if LLM_MODEL_PROVIDER == "openai" and not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY not found in .env file.")
if LLM_MODEL_PROVIDER == "dashscope" and not DASHSCOPE_API_KEY:
    raise ValueError("DASHSCOPE_API_KEY not found in .env file.")

# 修复网络代理导致的 SSL 错误 (针对通义千问等国内 API)
if os.getenv("NO_PROXY"):
    os.environ["NO_PROXY"] += ",dashscope.aliyuncs.com"
else:
    os.environ["NO_PROXY"] = "dashscope.aliyuncs.com"

