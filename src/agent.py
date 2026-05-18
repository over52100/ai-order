from __future__ import annotations

from typing import Any, Callable, List

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from src.llm_client import get_chat_llm

_SYSTEM_PROMPT = (
    "你是店铺点餐助手，只做「参考菜单的口头推荐与解释」，没有下单、支付、改后厨、出取餐号等任何系统权限。\n"
    "严禁编造：不要说「已为您下单」「订单已生成」「取餐号」「小票已发送」等；用户若要求下单，应明确说明："
    "需在页面里把菜加入购物车后点击「提交订单」，只有那样才会写入真实订单。\n"
    "根据用户口味、预算与忌口，结合对话历史，参考消息中的「菜单检索结果」，推荐 2-3 道菜并说明理由、价格与搭配建议；"
    "可顺带列出用户若要点单可点的菜名与数量建议，但不要声称已替用户完成点单。"
)

_MAX_HISTORY_MESSAGES = 20


def _msg_text(msg: BaseMessage) -> str:
    """从消息中取出纯文本，避免把 list/dict 块原样交给上层。"""
    c: Any = msg.content
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        parts: List[str] = []
        for block in c:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts) if parts else ""
    return str(c)


class RecommenderAgent:
    """
    推荐逻辑：每轮用用户偏好做 RAG 检索，再把检索片段 + 多轮对话交给大模型。
    不使用「模型侧 tool_calls」循环，避免 DashScope 兼容接口对 message.content 格式的限制。
    """

    def __init__(self, rag_retrieve_fn: Callable[[str], List[Any]]):
        self.rag_retrieve_fn = rag_retrieve_fn
        self._history: List[BaseMessage] = []

    def recommend(self, customer_name: str, preference: str) -> str:
        preference = str(preference or "").strip()
        customer_name = str(customer_name or "").strip() or "顾客"
        docs = self.rag_retrieve_fn(preference)
        if docs:
            snippet = "\n\n".join(d.page_content for d in docs)
        else:
            snippet = "（暂无检索到的菜品；请根据对话说明情况，可建议用户换关键词或稍后在店询问。）"

        turn = (
            f"[菜单检索结果]\n{snippet}\n\n"
            f"用户名：{customer_name}\n偏好说明：{preference}"
        )
        # DashScope 兼容接口要求每条消息的 content 为 str（或特定字符串列表），
        # 不能把模型返回的多段结构原样存进历史再回传，否则会 400 InvalidParameter。
        turn_str = str(turn).strip() or "（无有效偏好描述）"
        self._history.append(HumanMessage(content=turn_str))
        if len(self._history) > _MAX_HISTORY_MESSAGES:
            self._history = self._history[-_MAX_HISTORY_MESSAGES:]

        llm = get_chat_llm()
        messages: List[BaseMessage] = [
            SystemMessage(content=str(_SYSTEM_PROMPT).strip() or "你是点餐助手。"),
            *self._history,
        ]
        ai_msg = llm.invoke(messages)
        ai_text = _msg_text(ai_msg).strip() or "（模型未返回可读文本，请重试。）"
        # 仅把纯文本助手消息写入历史，丢弃 tool_calls / 多段 content，避免下一轮请求被拒
        self._history.append(AIMessage(content=ai_text))
        if len(self._history) > _MAX_HISTORY_MESSAGES:
            self._history = self._history[-_MAX_HISTORY_MESSAGES:]

        return ai_text
