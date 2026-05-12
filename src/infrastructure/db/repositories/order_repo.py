from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from typing import Optional, List, Dict, Any

from src.infrastructure.db.models import Order
from src.infrastructure.db.repositories.base_repo import BaseRepository


class OrderRepository(BaseRepository[Order]):
    """Репозиторий для работы с заказами"""

    def __init__(self, model, session: AsyncSession):
        super().__init__(model, session)

    async def get_by_room_id(self, room_id: int, limit: int = None) -> List[Order]:
        """Получить все заказы комнаты (с сортировкой по дате)"""
        query = select(self.model).where(self.model.room_id == room_id).order_by(self.model.created_at.desc())

        if limit:
            query = query.limit(limit)

        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_by_status(self, status: str) -> List[Order]:
        """Получить заказы по статусу"""
        result = await self.session.execute(
            select(self.model).where(self.model.status == status)
        )
        return result.scalars().all()

    async def update_status(self, order_id: int, new_status: str) -> Optional[Order]:
        """Обновить статус заказа"""
        return await self.update(order_id, status=new_status)

    async def get_with_details(self, order_id: int) -> Optional[Dict[str, Any]]:
        """Получить заказ с деталями (бар и услуги)"""
        from src.infrastructure.db.models import OrderBar, OrderService

        # Получаем заказ
        order = await self.get(order_id)
        if not order:
            return None

        # Получаем барные позиции
        bar_result = await self.session.execute(
            select(OrderBar).where(OrderBar.order_id == order_id)
        )
        bar_orders = bar_result.scalars().all()

        # Получаем сервисные позиции
        service_result = await self.session.execute(
            select(OrderService).where(OrderService.order_id == order_id)
        )
        service_orders = service_result.scalars().all()

        return {
            "order": order,
            "bar_orders": bar_orders,
            "service_orders": service_orders
        }