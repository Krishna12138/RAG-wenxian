import streamlit as st
import requests
import os

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

def uploader_page():
    st.title("📚 知识库管理")

    st.write("上传您的文献 (PDF/TXT) 以构建知识库。")

    # 封装一个上传函数以便复用
    def handle_upload(file, col_name):
        with st.spinner(f"正在处理文件 '{file.name}' 并存入知识库 '{col_name}'..."):
            files = {"file": (file.name, file.getvalue(), file.type)}
            try:
                response = requests.post(
                    f"{BACKEND_URL}/api/knowledge/uploadfile",
                    files=files,
                    params={"collection_name": col_name}
                )
                if response.status_code == 200:
                    st.success(f"文件 '{file.name}' 已成功添加到 '{col_name}'！")
                    return True
                else:
                    st.error(f"上传失败: {response.status_code} - {response.text}")
                    return False
            except Exception as e:
                st.error(f"发生错误: {e}")
                return False

    collection_name = st.text_input("请输入或选择一个知识库名称 (例如: my_research_papers)", value="default_collection")
    uploaded_file = st.file_uploader("选择一个 PDF 或 TXT 文件", type=["pdf", "txt"], key="main_uploader")

    if uploaded_file is not None:
        if st.button("上传并处理", key="main_upload_btn"):
            if handle_upload(uploaded_file, collection_name):
                st.rerun()

    st.subheader("现有知识库")
    col1, col2 = st.columns([3, 1])
    with col1:
        if st.button("刷新知识库列表"):
            st.rerun()
    
    try:
        response = requests.get(f"{BACKEND_URL}/api/knowledge/collections")
        if response.status_code == 200:
            collections = response.json()
            if collections:
                for col in collections:
                    with st.expander(f"📁 {col}"):
                        c1, c2 = st.columns([4, 1])
                        c1.write(f"**知识库名称**: {col}")
                        
                        # 重命名功能
                        with c1.popover("✏️ 重命名"):
                            new_name = st.text_input("输入新名称", value=col, key=f"rename_input_{col}")
                            if st.button("保存新名称", key=f"btn_rename_{col}"):
                                if new_name and new_name != col:
                                    rename_resp = requests.put(
                                        f"{BACKEND_URL}/api/knowledge/collections/{col}",
                                        params={"new_name": new_name}
                                    )
                                    if rename_resp.status_code == 200:
                                        st.success(f"已重命名为: {new_name}")
                                        st.rerun()
                                    else:
                                        st.error(f"重命名失败: {rename_resp.text}")
                                elif new_name == col:
                                    st.info("名称未改变")
                                else:
                                    st.warning("名称不能为空")

                        # 使用 popover 来确认删除，防止误删
                        with c2.popover("🗑️ 删除知识库"):
                            st.warning(f"确定要删除知识库 '{col}' 吗？此操作不可逆！")
                            if st.button("确认删除", key=f"btn_del_col_{col}", type="primary"):
                                del_resp = requests.delete(f"{BACKEND_URL}/api/knowledge/collections/{col}")
                                if del_resp.status_code == 200:
                                    st.success(f"已删除知识库: {col}")
                                    st.rerun()
                                else:
                                    st.error(f"删除失败: {del_resp.text}")

                        st.divider()
                        
                        # 补充上传功能
                        st.write("➕ **补充上传新论文**")
                        supp_file = st.file_uploader(f"为 '{col}' 上传新文件", type=["pdf", "txt"], key=f"supp_upload_{col}")
                        if supp_file:
                            if st.button(f"确认添加至 '{col}'", key=f"btn_supp_upload_{col}"):
                                if handle_upload(supp_file, col):
                                    st.rerun()

                        st.write("📄 **包含的论文列表**")
                        
                        # 获取文档列表
                        try:
                            docs_resp = requests.get(f"{BACKEND_URL}/api/knowledge/collections/{col}/documents")
                            if docs_resp.status_code == 200:
                                docs = docs_resp.json()
                                if docs:
                                    for doc in docs:
                                        dc1, dc2 = st.columns([5, 1])
                                        dc1.markdown(f"- {doc}")
                                        if dc2.button("删除论文", key=f"del_doc_{col}_{doc}", help=f"从 {col} 中删除 {doc}"):
                                            doc_del_resp = requests.delete(f"{BACKEND_URL}/api/knowledge/collections/{col}/documents/{doc}")
                                            if doc_del_resp.status_code == 200:
                                                st.success(f"已删除论文: {doc}")
                                                st.rerun()
                                            else:
                                                st.error(f"删除论文失败: {doc_del_resp.text}")
                                else:
                                    st.info("该知识库中暂无论文。")
                            else:
                                st.error(f"获取论文列表失败: {docs_resp.status_code}")
                        except Exception as e:
                            st.error(f"获取论文列表发生错误: {e}")
            else:
                st.info("暂无知识库。请上传文件创建。")
        else:
            st.error(f"获取知识库列表失败: {response.status_code}")
    except Exception as e:
        st.error(f"发生错误: {e}")
