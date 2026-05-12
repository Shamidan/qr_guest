from typing import List, Dict, Any
from src.infrastructure.client.bar_client import BarClient


class MenuService:
    """Сервис для работы с меню бара"""

    def __init__(self, bar_client: BarClient):
        self.bar_client = bar_client

    async def get_bar_storage(self) -> List[Dict[str, Any]]:
        """
        Получить текущие остатки на складе бара

        Returns:
            Список товаров: [{"name": "пиво", "quantity": 10}, ...]
        """
        storage = await self.bar_client.get_storage()
        return storage