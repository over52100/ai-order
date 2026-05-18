from datetime import datetime
from typing import List
from uuid import uuid4

from pydantic import BaseModel, Field

#菜品
class MenuItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    category: str
    price: float
    description: str = ""
    tags: List[str] = Field(default_factory=list)
    available: bool = True

#点的一道菜和数量
class OrderItem(BaseModel):
    menu_item_id: str
    name: str
    unit_price: float
    quantity: int

#订单
class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    customer_name: str
    items: List[OrderItem]
    total_amount: float
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
