#业务服务层
from typing import Dict, List, Tuple

from src.models import MenuItem, Order, OrderItem
from src.storage import JsonStorage


class OrderingService:
    def __init__(self, storage: JsonStorage):
        self.storage = storage
#添加菜品
    def create_menu_item(
        self, name: str, category: str, price: float, description: str, tags: str, available: bool
    ) -> MenuItem:
        item = MenuItem(
            name=name.strip(),
            category=category.strip(),
            price=float(price),
            description=description.strip(),
            tags=[t.strip() for t in tags.split(",") if t.strip()],
            available=available,
        )
        return self.storage.add_menu_item(item)

    def list_menu(self) -> List[MenuItem]:
        return self.storage.list_menu()

    def list_orders(self) -> List[Order]:
        return self.storage.list_orders()

    def create_order(
        self, customer_name: str, cart: List[Tuple[str, int]]
    ) -> Order:
        menu = {item.id: item for item in self.storage.list_menu() if item.available}
        order_items: List[OrderItem] = []

        for menu_id, quantity in cart:
            if menu_id not in menu:
                continue
            dish = menu[menu_id]
            qty = max(1, int(quantity))
            order_items.append(
                OrderItem(
                    menu_item_id=dish.id,
                    name=dish.name,
                    unit_price=dish.price,
                    quantity=qty,
                )
            )

        total = round(sum(i.unit_price * i.quantity for i in order_items), 2)
        order = Order(customer_name=customer_name.strip() or "匿名用户", items=order_items, total_amount=total)
        return self.storage.save_order(order)

    def order_dashboard(self) -> Dict[str, float]:
        orders = self.storage.list_orders()
        total_revenue = round(sum(o.total_amount for o in orders), 2)
        order_count = len(orders)
        avg_ticket = round(total_revenue / order_count, 2) if order_count else 0.0
        return {
            "total_revenue": total_revenue,
            "order_count": order_count,
            "avg_ticket": avg_ticket,
        }
