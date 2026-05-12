import httpx
from typing import List, Dict, Any
from src.settings import settings


class BarClient:
    """HTTP клиент для взаимодействия с мок-сервисом бара"""

    def __init__(self):
        self.base_url = settings.BAR_MOCK_URL
        self.timeout = settings.HTTP_TIMEOUT

    async def get_storage(self) -> List[Dict[str, Any]]:
        """Получить список товаров на складе бара"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(f"{self.base_url}/storage")
            response.raise_for_status()
            return response.json()

    async def create_order(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Создать заказ в баре"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/create_order",
                json={"items": items}
            )
            response.raise_for_status()
            return response.json()

    async def update_order_status(self, order_id: str, status: str) -> Dict[str, Any]:
        """Обновить статус заказа в баре (вызывается вебхуком из бара)"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/update_order_status",
                json={"order_id": order_id, "status": status}
            )
            response.raise_for_status()
            return response.json()

    async def delete_order(self, order_id: str) -> bool:
        """Удалить заказ в баре"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.delete(f"{self.base_url}/order/{order_id}")
            response.raise_for_status()
            return True

    async def update_main_order_id(self, bar_order_id: str, main_order_id: int) -> None:
        """Обновить main_order_id в мок-сервисе"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            await client.post(
                f"{self.base_url}/update_main_order_id",
                json={"order_id": bar_order_id, "main_order_id": main_order_id}
            )

bar_client = BarClient()