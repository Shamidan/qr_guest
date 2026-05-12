from pydantic import BaseModel, ConfigDict
from typing import List, Literal
from enum import Enum


class OrderStatus(str, Enum):
    CREATED = "created"
    AWAIT = "await"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class ItemType(str, Enum):
    BAR = "bar"
    SERVICE = "service"


class OrderItem(BaseModel):
    """Позиция в заказе (приходит от клиента)"""
    type: ItemType
    name: str
    quantity: int = 1
    price: float

    model_config = ConfigDict(from_attributes=True)


class OrderItemInternal(BaseModel):
    """Внутреннее представление позиции с подсчитанной стоимостью"""
    type: ItemType
    name: str
    quantity: int
    price: float
    total: float


class CreateOrderRequest(BaseModel):
    """Запрос на создание заказа"""
    room_id: int
    items: List[OrderItem]

    model_config = ConfigDict(from_attributes=True)


class CreateOrderResponse(BaseModel):
    """Ответ при создании заказа"""
    order_id: int
    status: OrderStatus
    total_price: float
    message: str = "Order created successfully"


class OrderStatusResponse(BaseModel):
    """Ответ на запрос статуса заказа"""
    order_id: int
    room_id: int
    status: OrderStatus
    total_price: float
    created_at: str
    bar_items: List[dict] = []
    service_items: List[dict] = []

    model_config = ConfigDict(from_attributes=True)


class CancelOrderResponse(BaseModel):
    """Ответ при отмене заказа"""
    order_id: int
    cancelled: bool
    message: str


class OrderDetailsResponse(BaseModel):
    """Детальная информация о заказе"""
    order_id: int
    room_id: int
    status: OrderStatus
    total_price: float
    created_at: str
    bar_items: List[dict] = []
    service_items: List[dict] = []
    can_cancel: bool = True  # можно ли отменить

    model_config = ConfigDict(from_attributes=True)