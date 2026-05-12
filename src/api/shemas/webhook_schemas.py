from pydantic import BaseModel
from typing import Literal


class WebhookUpdateRequest(BaseModel):
    """Запрос от мок-сервиса на обновление статуса заказа"""
    order_id: int  # ID заказа в основном сервисе
    type: Literal["bar", "service"]
    external_order_id: str  # ID заказа в мок-сервисе
    new_status: Literal["in_progress", "completed"]

    model_config = {"from_attributes": True}


class WebhookUpdateResponse(BaseModel):
    """Ответ на вебхук запрос"""
    success: bool
    message: str