import streamlit as st
import requests
import os
from uploader import uploader_page

# 配置页面
st.set_page_config(page_title="智能文献问答系统", layout="wide")

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# 侧边栏导航
st.sidebar.title("导航")
page = st.sidebar.radio("选择功能", ["文献问答", "知识库管理"])

if page == "知识库管理":
    uploader_page()
else:
    st.title("💬 智能文献问答")

    # 获取知识库集合列表
    @st.cache_data(ttl=300) # 缓存集合列表5分钟
    def get_collections():
        try:
            response = requests.get(f"{BACKEND_URL}/api/knowledge/collections")
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"获取知识库列表失败: {response.status_code} - {response.text}")
                return []
        except requests.exceptions.ConnectionError:
            st.error("无法连接到后端服务。请确保后端服务正在运行。")
            return []
        except Exception as e:
            st.error(f"发生错误: {e}")
            return []

    collections = get_collections()
    
    if not collections:
        st.warning("当前没有可用的知识库。请前往 '知识库管理' 页面上传文献。")
        st.stop()

    selected_collection = st.selectbox("选择知识库", collections)

    # 初始化聊天历史
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # 显示历史消息
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 聊天输入
    if prompt := st.chat_input("请输入您的问题..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            message_placeholder = st.empty()
            full_response = ""
            try:
                # 首先获取召回的文档块
                docs_resp = requests.post(
                    f"{BACKEND_URL}/api/chat/relevant_docs",
                    json={"question": prompt, "collection_name": selected_collection}
                )
                if docs_resp.status_code == 200:
                    relevant_docs = docs_resp.json().get("docs", [])
                    with st.expander("🔍 查看召回的参考资料"):
                        for i, doc in enumerate(relevant_docs):
                            st.markdown(f"**资料 {i+1}** (来自: {doc['metadata'].get('source', '未知')}):")
                            st.info(doc['content'])
                
                # 然后流式获取回答
                with requests.post(
                    f"{BACKEND_URL}/api/chat/stream_chat",
                    json={"question": prompt, "collection_name": selected_collection},
                    stream=True
                ) as response:
                    if response.status_code == 200:
                        for chunk in response.iter_content(chunk_size=1024):
                            if chunk:
                                full_response += chunk.decode("utf-8")
                                message_placeholder.markdown(full_response + "▌")
                        message_placeholder.markdown(full_response)
                    else:
                        st.error(f"后端请求失败: {response.status_code} - {response.text}")
                        full_response = "抱歉，我无法回答您的问题。"
                        message_placeholder.markdown(full_response)
            except requests.exceptions.ConnectionError:
                st.error("无法连接到后端服务。请确保后端服务正在运行。")
                full_response = "抱歉，后端服务未运行，请稍后再试。"
                message_placeholder.markdown(full_response)
            except Exception as e:
                st.error(f"发生错误: {e}")
                full_response = "抱歉，发生未知错误。"
                message_placeholder.markdown(full_response)
        st.session_state.messages.append({"role": "assistant", "content": full_response})
