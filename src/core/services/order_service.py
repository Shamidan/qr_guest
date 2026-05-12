from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from datetime import datetime

from src.api.shemas.order_schemas import (
    CreateOrderRequest,
    CreateOrderResponse,
    OrderStatusResponse,
    CancelOrderResponse,
    OrderItem,
    OrderItemInternal,
    OrderStatus
)
from src.infrastructure.db.repositories.order_repo import OrderRepository
from src.infrastructure.db.repositories.room_repo import RoomRepository
from src.infrastructure.db.models import Order as OrderModel, OrderBar as OrderBarModel, \
    OrderService as OrderServiceModel
from src.infrastructure.client.bar_client import BarClient
from src.infrastructure.client.service_client import ServiceClient


class OrderService:
    """Сервис для управления заказами"""

    def __init__(
            self,
            db: AsyncSession,
            bar_client: BarClient,
            service_client: ServiceClient
    ):
        self.db = db
        self.order_repo = OrderRepository(OrderModel, db)
        self.room_repo = RoomRepository(db)
        self.bar_client = bar_client
        self.service_client = service_client

    async def create_order(
            self,
            room_id: int,
            items: List[OrderItem]
    ) -> CreateOrderResponse:
        """Создание нового заказа"""

        # 1. Проверяем существование комнаты
        room = await self.room_repo.get_by_id(room_id)
        if not room:
            raise ValueError(f"Room {room_id} not found")

        # 2. Разделяем барные и сервисные позиции
        bar_items = [item for item in items if item.type.value == "bar"]
        service_items = [item for item in items if item.type.value == "service"]

        if not bar_items and not service_items:
            raise ValueError("No items in order")

        # 3. Считаем общую стоимость
        total_price = sum(item.price * item.quantity for item in items)

        # 4. Создаем заказ в БД со статусом CREATED
        order = await self.order_repo.create(
            room_id=room_id,
            status=OrderStatus.CREATED.value,
            total_price=total_price
        )

        try:
            # 5. Обрабатываем барные позиции (отправляем в мок-сервис)
            if bar_items:
                bar_items_data = [
                    {"name": item.name, "quantity": item.quantity, "price": item.price}
                    for item in bar_items
                ]
                bar_response = await self.bar_client.create_order(bar_items_data)
                bar_order_id = bar_response.get("order_id")
                try:
                    await self.bar_client.update_main_order_id(bar_order_id, order.id)
                except Exception as e:
                    print(f"Failed to update main_order_id: {e}")

                # Сохраняем OrderBar
                self.db.add(OrderBarModel(
                    order_id=order.id,
                    bar_order_id=bar_order_id,
                    items=bar_items_data,
                    status="pending"
                ))

            # 6. Обрабатываем сервисные позиции
            # В create_order методе, после создания сервисного заказа
            # При создании OrderService, ОБЯЗАТЕЛЬНО сохраняй service_order_id
            if service_items:
                for item in service_items:
                    service_response = await self.service_client.create_order(
                        service_name=item.name,
                        room_id=room_id
                    )
                    service_order_id = service_response.get("order_id")

                    # Отправляем main_order_id в мок услуг
                    try:
                        await self.service_client.update_main_order_id(service_order_id, order.id)
                    except Exception as e:
                        print(f"Failed to update service main_order_id: {e}")

                    # СОХРАНЯЕМ service_order_id и статус
                    self.db.add(OrderServiceModel(
                        order_id=order.id,
                        service_name=item.name,
                        price=item.price,
                        status="pending",  # <-- начальный статус
                        service_order_id=service_order_id  # <-- ЭТО ВАЖНО!
                    ))

            # 7. Меняем статус заказа на AWAIT
            await self.order_repo.update(order.id, status=OrderStatus.AWAIT.value)
            await self.db.commit()

            return CreateOrderResponse(
                order_id=order.id,
                status=OrderStatus.AWAIT,
                total_price=total_price
            )

        except Exception as e:
            # Если что-то пошло не так - откатываем заказ
            await self.db.rollback()
            await self.order_repo.delete(order.id)
            raise Exception(f"Failed to create order: {str(e)}")

    async def get_order_status(self, order_id: int) -> OrderStatusResponse | None:
        """Получение статуса заказа"""
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            return None

        # Получаем барные и сервисные позиции
        bar_items = []
        service_items = []

        bar_result = await self.db.execute(
            select(OrderBarModel).where(OrderBarModel.order_id == order_id)
        )
        bar_orders = bar_result.scalars().all()
        for bo in bar_orders:
            bar_items.append({"bar_order_id": bo.bar_order_id, "items": bo.items, "status": bo.status})

        service_result = await self.db.execute(
            select(OrderServiceModel).where(OrderServiceModel.order_id == order_id)
        )
        service_orders = service_result.scalars().all()
        for so in service_orders:
            service_items.append({"service_name": so.service_name, "price": so.price, "status": so.status})

        return OrderStatusResponse(
            order_id=order.id,
            room_id=order.room_id,
            status=OrderStatus(order.status),
            total_price=order.total_price,
            created_at=order.created_at.isoformat() if order.created_at else "",
            bar_items=bar_items,
            service_items=service_items
        )

    async def cancel_order(self, order_id: int) -> CancelOrderResponse:
        """Отмена заказа (только если статус CREATED или AWAIT)"""
        order = await self.order_repo.get_by_id(order_id)
        if not order:
            return CancelOrderResponse(
                order_id=order_id,
                cancelled=False,
                message="Order not found"
            )

        # Проверяем статус
        if order.status not in [OrderStatus.CREATED.value, OrderStatus.AWAIT.value]:
            return CancelOrderResponse(
                order_id=order_id,
                cancelled=False,
                message=f"Cannot cancel order in status {order.status}"
            )

        try:
            # Отменяем заказы в мок-сервисах
            # Получаем барные заказы
            bar_result = await self.db.execute(
                select(OrderBarModel).where(OrderBarModel.order_id == order_id)
            )
            bar_orders = bar_result.scalars().all()

            for bar_order in bar_orders:
                try:
                    await self.bar_client.delete_order(bar_order.bar_order_id)
                except Exception as e:
                    print(f"Error deleting bar order {bar_order.bar_order_id}: {e}")

            # Удаляем заказ из БД (каскадно удалит связанные OrderBar и OrderService)
            await self.order_repo.delete(order_id)
            await self.db.commit()

            return CancelOrderResponse(
                order_id=order_id,
                cancelled=True,
                message="Order cancelled successfully"
            )

        except Exception as e:
            await self.db.rollback()
            return CancelOrderResponse(
                order_id=order_id,
                cancelled=False,
                message=f"Failed to cancel order: {str(e)}"
            )