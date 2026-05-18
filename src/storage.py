#数据存储层
import json
import os
from typing import List

from src.models import MenuItem, Order


def _ensure_file(path: str, default_data):
    """若文件不存在、为空或 JSON 损坏，则写入 default_data。"""
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    need_write = True
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read()
            if raw.strip():
                json.loads(raw)
                need_write = False
        except (json.JSONDecodeError, OSError):
            need_write = True
    if need_write:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default_data, f, ensure_ascii=False, indent=2)


class JsonStorage:
    #判断这两个参数是不是空的，如果是就给一个空列表
    def __init__(self, menu_file: str, order_file: str):
        self.menu_file = menu_file
        self.order_file = order_file
        _ensure_file(self.menu_file, [])
        _ensure_file(self.order_file, [])
    #把menu_file转化成json然后转换为menuitem列表
    def list_menu(self) -> List[MenuItem]:
        with open(self.menu_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [MenuItem(**item) for item in data]
    #添加菜品
    def add_menu_item(self, item: MenuItem) -> MenuItem:
        menu = self.list_menu()
        menu.append(item)
        with open(self.menu_file, "w", encoding="utf-8") as f:
            json.dump([m.model_dump() for m in menu], f, ensure_ascii=False, indent=2)
        return item
    #读取订单，转换json

    def list_orders(self) -> List[Order]:
        with open(self.order_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [Order(**item) for item in data]
    #

    def save_order(self, order: Order) -> Order:
        orders = self.list_orders()
        orders.append(order)
        with open(self.order_file, "w", encoding="utf-8") as f:
            json.dump([o.model_dump() for o in orders], f, ensure_ascii=False, indent=2)
        return order
