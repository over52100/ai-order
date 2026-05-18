from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from src.config import require_ali_api_key, settings
from src.models import MenuItem


def _make_embeddings():
    """
    嵌入：有 API Key 时优先用百炼官方 SDK（DashScopeEmbeddings），避免
    OpenAI 兼容 /embeddings 与 LangChain 组合触发「contents is neither str nor list of str」类 400。
    聊天仍走 OpenAI 兼容 Chat（llm_client）。
    """
    key = (settings.ali_api_key or "").strip()
    if not key:
        return OpenAIEmbeddings(
            api_key=key,
            base_url=settings.ali_base_url,
            model="text-embedding-v3",
        )
    try:
        from langchain_community.embeddings import DashScopeEmbeddings
    except ImportError as e:
        raise ImportError(
            "使用向量检索需要安装 dashscope 包：pip install dashscope"
        ) from e
    return DashScopeEmbeddings(
        model="text-embedding-v3",
        dashscope_api_key=key,
    )


class MenuRAG:
    def __init__(self):
        self.embeddings = _make_embeddings()
        self.vector_store = Chroma(
            collection_name="menu_items",
            embedding_function=self.embeddings,
            persist_directory=settings.vector_db_dir,
        )
#输入一个MenuItem菜单，返回Document类型的，并且调用方便
    @staticmethod
    def _to_doc(item: MenuItem) -> Document:
        content = (
            f"菜名: {item.name}\n分类: {item.category}\n价格: {item.price}\n"
            f"描述: {item.description}\n标签: {','.join(item.tags)}\n可售: {item.available}"
        )
        return Document(page_content=content, metadata={"id": item.id, "name": item.name})
#保证向量数据库里的信息，和餐厅实际的菜单完全一致
    def rebuild(self, menu_items: List[MenuItem]) -> int:
        require_ali_api_key("向量库重建与嵌入")
        self.embeddings = _make_embeddings()
        self.vector_store = Chroma(
            collection_name="menu_items",
            embedding_function=self.embeddings,
            persist_directory=settings.vector_db_dir,
        )
        existing = self.vector_store.get()
        ids = existing.get("ids", [])
        if ids:
                self.vector_store.delete(ids=ids)

        docs = [self._to_doc(i) for i in menu_items if i.available]
        if docs:
            self.vector_store.add_documents(docs)
        return len(docs)
#从向量数据库中检索与用户查询最相关的菜品信息。
    def retrieve(self, query: str, top_k: int = 4) -> List[Document]:
        require_ali_api_key("菜单检索（RAG）")
        q = str(query or "").strip()
        if not q:
            return []
        return self.vector_store.similarity_search(q, k=top_k)
