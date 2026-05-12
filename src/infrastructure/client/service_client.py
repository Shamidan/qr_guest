import httpx
from typing import List, Dict, Any
from src.settings import settings


class ServiceClient:
    """HTTP клиент для взаимодействия с мок-сервисом услуг"""

    def __init__(self):
        self.base_url = settings.SERVICE_MOCK_URL
        self.timeout = settings.HTTP_TIMEOUT

    async def get_services_list(self) -> List[Dict[str, Any]]:
        """Получить список доступных услуг"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(f"{self.base_url}/services")
            response.raise_for_status()
            return response.json()

    async def create_order(self, service_name: str, room_id: int) -> Dict[str, Any]:
        """Создать заказ на услугу"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/create_order",
                json={"service_name": service_name, "room_id": room_id}
            )
            response.raise_for_status()
            return response.json()

    async def delete_order(self, order_id: str) -> bool:
        """Удалить заказ в сервисе"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.delete(f"{self.base_url}/order/{order_id}")
            response.raise_for_status()
            return True

    async def update_main_order_id(self, service_order_id: str, main_order_id: int) -> bool:
        """Обновить main_order_id в мок-сервисе услуг"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/update_main_order_id",
                json={"order_id": service_order_id, "main_order_id": main_order_id}
            )
            response.raise_for_status()
            result = response.json()
            return result.get("success", False)


service_client = ServiceClient()