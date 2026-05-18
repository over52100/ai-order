"""
Gradio 入口：商户菜单 / 客户点餐+AI 推荐 / 订单看板。
在项目根目录执行: python app.py
"""
from __future__ import annotations

from typing import List, Optional, Tuple

import gradio as gr

from src.agent import RecommenderAgent
from src.config import settings
from src.rag import MenuRAG
from src.service import OrderingService
from src.storage import JsonStorage

storage = JsonStorage(settings.menu_file, settings.order_file)
service = OrderingService(storage)
menu_rag = MenuRAG()


def _menu_choices() -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    for m in service.list_menu():
        if not m.available:
            continue
        label = f"{m.name}  ¥{m.price}  ({m.category})"
        out.append((label, m.id))
    return out


def refresh_menu_table() -> Tuple[str, object]:
    rows = []
    for m in service.list_menu():
        rows.append(
            [m.id, m.name, m.category, m.price, m.description, ",".join(m.tags), "是" if m.available else "否"]
        )
    df = gr.update(value=rows)
    return "已刷新菜单列表。", df


def add_menu_item_ui(
    name: str, category: str, price: str, description: str, tags: str, available: bool
) -> Tuple[str, object, object]:
    try:
        if not name or not name.strip():
            return "请填写菜名。", gr.update(), gr.update()
        p = float(price)
        item = service.create_menu_item(
            name.strip(),
            category.strip() or "未分类",
            p,
            description or "",
            tags or "",
            bool(available),
        )
        msg = f"已添加：{item.name}（id={item.id}）"
        _, df = refresh_menu_table()
        dd = gr.update(choices=_menu_choices())
        return msg, df, dd
    except Exception as e:
        return f"添加失败：{e}", gr.update(), gr.update()


def rebuild_vectors_ui() -> str:
    try:
        n = menu_rag.rebuild(storage.list_menu())
        return f"向量库已重建，共索引 {n} 道可售菜品。"
    except Exception as e:
        return f"重建失败（请检查 .env 与网络）：{e}"


def cart_add(cart: List[Tuple[str, int]], menu_id: str, qty: int) -> Tuple[str, List[Tuple[str, int]]]:
    if not menu_id:
        return "请先选择菜品。", cart
    q = max(1, int(qty))
    merged = dict(cart)
    merged[menu_id] = merged.get(menu_id, 0) + q
    new_cart = list(merged.items())
    lines = []
    menu = {m.id: m for m in service.list_menu()}
    for mid, n in new_cart:
        m = menu.get(mid)
        name = m.name if m else mid
        lines.append(f"{name} x{n}")
    return "购物车：" + "；".join(lines) if lines else "购物车为空", new_cart


def cart_clear() -> Tuple[str, List[Tuple[str, int]]]:
    return "购物车已清空。", []


def submit_order_ui(customer: str, cart: List[Tuple[str, int]]) -> str:
    if not cart:
        return "购物车为空，无法下单。"
    try:
        order = service.create_order(customer or "匿名用户", cart)
        names = "、".join(f"{i.name}x{i.quantity}" for i in order.items)
        return f"下单成功！订单号 {order.id}，合计 ¥{order.total_amount}\n明细：{names}"
    except Exception as e:
        return f"下单失败：{e}"


def ai_recommend_ui(
    customer: str, preference: str, agent_holder: Optional[RecommenderAgent]
) -> Tuple[str, RecommenderAgent]:
    agent = agent_holder or RecommenderAgent(lambda q: menu_rag.retrieve(q))
    if not preference or not preference.strip():
        return "请填写口味或预算等偏好。", agent
    try:
        text = agent.recommend(customer or "顾客", preference.strip())
        return text, agent
    except Exception as e:
        return f"推荐失败（请检查 API Key 与网络）：{e}", agent


def orders_table_ui() -> object:
    rows = []
    for o in service.list_orders():
        items = "；".join(f"{i.name}x{i.quantity}" for i in o.items)
        rows.append([o.id, o.customer_name, o.total_amount, o.created_at, items])
    return gr.update(value=rows)


def dashboard_stats_ui() -> str:
    s = service.order_dashboard()
    return (
        f"总营业额：¥{s['total_revenue']}\n"
        f"订单数：{s['order_count']}\n"
        f"客单价：¥{s['avg_ticket']}"
    )


def build_app():
    menu_headers = ["ID", "名称", "分类", "价格", "描述", "标签", "可售"]
    order_headers = ["订单ID", "顾客", "金额", "时间", "明细"]

    with gr.Blocks(title="AI 点餐系统（教学版）") as demo:
        gr.Markdown("# AI 点餐系统\n商户管理 / 顾客点餐与 AI 推荐 / 订单看板")

        agent_state = gr.State(None)

        with gr.Tab("菜单管理（商户）"):
            gr.Markdown("新增菜品后，可点击「重建向量库」让检索与推荐使用最新菜单。")
            with gr.Row():
                name = gr.Textbox(label="菜名", placeholder="例如：招牌牛肉面")
                category = gr.Textbox(label="分类", placeholder="面食 / 饮品 …")
                price = gr.Textbox(label="价格", placeholder="28")
            with gr.Row():
                description = gr.Textbox(label="描述", lines=2)
                tags = gr.Textbox(label="标签（逗号分隔）", placeholder="辣,推荐,午餐")
                available = gr.Checkbox(label="可售", value=True)
            with gr.Row():
                btn_add = gr.Button("新增菜单", variant="primary")
                btn_refresh_m = gr.Button("刷新菜单表格")
                btn_rebuild = gr.Button("重建向量库")
            status_m = gr.Textbox(label="状态", interactive=False)
            table_m = gr.Dataframe(headers=menu_headers, label="当前菜单", wrap=True)

        cart_state = gr.State([])

        with gr.Tab("客户点餐"):
            gr.Markdown("从下拉框选菜加入购物车，可填写偏好让 AI 结合菜单检索做推荐（每会话独立记忆）。")
            customer = gr.Textbox(label="称呼", placeholder="李先生")
            with gr.Row():
                dish_dd = gr.Dropdown(label="选择菜品", choices=_menu_choices(), value=None)
                qty = gr.Number(label="数量", value=1, minimum=1, precision=0)
                btn_add_cart = gr.Button("加入购物车")
            cart_text = gr.Textbox(label="购物车", interactive=False)
            with gr.Row():
                btn_clear = gr.Button("清空购物车")
                btn_order = gr.Button("提交订单", variant="primary")
            order_status = gr.Textbox(label="下单结果", interactive=False)

            gr.Markdown(
                "### AI 推荐（RAG + 对话）\n"
                "**说明：** 此处仅为参考推荐，**不会自动下单**。要生成真实订单，请用上方购物车加入菜品后点击 **「提交订单」**。"
            )
            preference = gr.Textbox(label="口味 / 预算 / 忌口", lines=2, placeholder="少辣，预算 50 元，不要海鲜")
            btn_rec = gr.Button("生成推荐")
            rec_out = gr.Textbox(label="推荐结果", lines=8, interactive=False)

            btn_add_cart.click(cart_add, [cart_state, dish_dd, qty], [cart_text, cart_state])
            btn_clear.click(cart_clear, None, [cart_text, cart_state])
            btn_order.click(submit_order_ui, [customer, cart_state], order_status)
            btn_rec.click(ai_recommend_ui, [customer, preference, agent_state], [rec_out, agent_state])

        with gr.Tab("订单看板"):
            btn_refresh_o = gr.Button("刷新订单与统计")
            stats = gr.Textbox(label="经营统计", interactive=False, lines=4)
            table_o = gr.Dataframe(headers=order_headers, label="订单列表", wrap=True)

        dd_menu = dish_dd

        btn_add.click(
            add_menu_item_ui,
            [name, category, price, description, tags, available],
            [status_m, table_m, dd_menu],
        )

        def _refresh_m():
            msg, df = refresh_menu_table()
            return msg, df, gr.update(choices=_menu_choices())

        btn_refresh_m.click(_refresh_m, None, [status_m, table_m, dd_menu])
        btn_rebuild.click(rebuild_vectors_ui, None, status_m)

        def _refresh_o():
            return dashboard_stats_ui(), orders_table_ui()

        btn_refresh_o.click(_refresh_o, None, [stats, table_o])

        demo.load(refresh_menu_table, None, [status_m, table_m])
        demo.load(lambda: gr.update(choices=_menu_choices()), None, dd_menu)

    return demo


if __name__ == "__main__":
    build_app().launch(server_name="127.0.0.1", server_port=7860)
