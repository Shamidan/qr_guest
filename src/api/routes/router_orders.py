from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.shemas.order_schemas import (
    CreateOrderRequest,
    CreateOrderResponse,
    OrderStatusResponse,
    CancelOrderResponse,
    OrderStatus
)
from src.infrastructure.db.models import Order as OrderModel
from src.core.services.order_service import OrderService
from src.infrastructure.db.repositories.order_repo import OrderRepository
from src.infrastructure.db.session_maker import get_session
from src.infrastructure.client.bar_client import BarClient
from src.infrastructure.client.service_client import ServiceClient

router = APIRouter(prefix="/orders", tags=["orders"])


async def get_order_service(
        db: AsyncSession = Depends(get_session),
        bar_client: BarClient = Depends(lambda: BarClient()),
        service_client: ServiceClient = Depends(lambda: ServiceClient())
) -> OrderService:
    """Dependency injection для OrderService"""
    return OrderService(db, bar_client, service_client)


@router.post("/", response_model=CreateOrderResponse, status_code=201)
async def create_order(
        request: CreateOrderRequest,
        order_service: OrderService = Depends(get_order_service)
):
    """
    Создать новый заказ

    - **room_id**: номер комнаты
    - **items**: список позиций (бар или услуги)
    """
    try:
        result = await order_service.create_order(
            room_id=request.room_id,
            items=request.items
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service error: {str(e)}")


@router.get("/{order_id}/status", response_model=OrderStatusResponse)
async def get_order_status(
        order_id: int,
        db: AsyncSession = Depends(get_session)
):
    """
    Получить статус заказа
    """
    from src.infrastructure.db.models import OrderBar, OrderService
    from sqlalchemy import select

    order_repo = OrderRepository(OrderModel, db)
    order = await order_repo.get_by_id(order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    # Получаем барные позиции
    bar_result = await db.execute(
        select(OrderBar).where(OrderBar.order_id == order_id)
    )
    bar_orders = bar_result.scalars().all()

    # Получаем сервисные позиции
    service_result = await db.execute(
        select(OrderService).where(OrderService.order_id == order_id)
    )
    service_orders = service_result.scalars().all()

    # Можно ли отменить
    can_cancel = order.status in ["created", "await"]

    return OrderStatusResponse(
        order_id=order.id,
        room_id=order.room_id,
        status=OrderStatus(order.status),
        total_price=order.total_price,
        created_at=order.created_at.isoformat() if order.created_at else "",
        bar_items=[{"items": bo.items, "status": bo.status} for bo in bar_orders],
        service_items=[{"name": so.service_name, "price": so.price} for so in service_orders],
        can_cancel=can_cancel  # <-- добавили
    )


@router.delete("/{order_id}", response_model=CancelOrderResponse)
async def cancel_order(
    order_id: int,
    order_service: OrderService = Depends(get_order_service)
):
    """
    Отменить заказ (только если статус created или await)
    """
    result = await order_service.cancel_order(order_id)
    if not result.cancelled:  # <-- ИСПРАВЛЕНО: используем .cancelled вместо ["cancelled"]
        raise HTTPException(status_code=400, detail=result.message)
    return result