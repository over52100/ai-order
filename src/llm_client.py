from langchain_openai import ChatOpenAI

from src.config import require_ali_api_key, settings


def get_chat_llm() -> ChatOpenAI:
    require_ali_api_key("大模型对话")
    return ChatOpenAI(
        model=settings.ali_chat_model,
        api_key=settings.ali_api_key,
        base_url=settings.ali_base_url,
        temperature=0.4,
    )
