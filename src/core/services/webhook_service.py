from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Literal

from src.infrastructure.db.repositories.order_repo import OrderRepository
from src.infrastructure.db.models import Order as OrderModel, OrderBar as OrderBarModel, \
    OrderService as OrderServiceModel, OrderStatus


class WebhookService:
    """Сервис для обработки вебхуков от мок-сервисов"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.order_repo = OrderRepository(OrderModel, db)

    async def process_status_update(self, order_id: int, service_type: str, external_order_id: str,
                                    new_status: str) -> None:

        order = await self.order_repo.get_by_id(order_id)
        if not order:
            print(f"Order {order_id} not found")
            return

        if service_type == "bar":
            result = await self.db.execute(
                select(OrderBarModel).where(OrderBarModel.bar_order_id == external_order_id)
            )
            bar_order = result.scalar_one_or_none()
            if bar_order:
                bar_order.status = new_status
                print(f"Bar order {external_order_id} -> {new_status}")

        elif service_type == "service":
            result = await self.db.execute(
                select(OrderServiceModel).where(OrderServiceModel.service_order_id == external_order_id)
            )
            service_order = result.scalar_one_or_none()
            if service_order:
                service_order.status = new_status
                print(f"Service order {external_order_id} -> {new_status}")

        # Обновляем общий статус и делаем commit
        await self._update_overall_order_status(order.id)
        await self.db.commit()  # <-- ОДИН COMMIT В КОНЦЕ

    async def _update_overall_order_status(self, order_id: int) -> None:
        """Обновить общий статус заказа на основе статусов подзаказов"""

        # Получаем актуальные подзаказы
        bar_result = await self.db.execute(
            select(OrderBarModel).where(OrderBarModel.order_id == order_id)
        )
        bar_orders = bar_result.scalars().all()

        service_result = await self.db.execute(
            select(OrderServiceModel).where(OrderServiceModel.order_id == order_id)
        )
        service_orders = service_result.scalars().all()

        print(f"📊 Order {order_id}: {len(bar_orders)} bar orders, {len(service_orders)} service orders")

        # Если нет подзаказов - ничего не делаем
        if not bar_orders and not service_orders:
            print(f"⚠️ Order {order_id} has no sub-orders")
            return

        # Проверяем статусы
        all_completed = True
        any_in_progress = False
        any_pending = False

        for bar_order in bar_orders:
            status = getattr(bar_order, 'status', 'pending')
            print(f"   Bar order status: {status}")
            if status == "completed":
                continue
            elif status == "in_progress":
                any_in_progress = True
                all_completed = False
            elif status == "pending":
                any_pending = True
                all_completed = False
            else:
                all_completed = False

        for service_order in service_orders:
            status = getattr(service_order, 'status', 'pending')
            print(f"   Service order status: {status}")
            if status == "completed":
                continue
            elif status == "in_progress":
                any_in_progress = True
                all_completed = False
            elif status == "pending":
                any_pending = True
                all_completed = False
            else:
                all_completed = False

        # Определяем новый статус (ВАЖНО: порядок важен!)
        if all_completed:
            new_status = OrderStatus.COMPLETED.value
        elif any_in_progress:
            new_status = OrderStatus.IN_PROGRESS.value
        elif any_pending:
            new_status = OrderStatus.AWAIT.value
        else:
            new_status = OrderStatus.AWAIT.value

        # Получаем актуальный заказ и обновляем статус
        order = await self.order_repo.get_by_id(order_id)
        if order and order.status != new_status:
            await self.order_repo.update_status(order_id, new_status)

            print(f"✅ Order {order_id} status updated from {order.status} to {new_status}")