from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from src.infrastructure.db.session_maker import get_session
from src.infrastructure.db.repositories.room_repo import RoomRepository
from src.infrastructure.db.repositories.order_repo import OrderRepository
from src.infrastructure.db.models import Order as OrderModel

router = APIRouter(prefix="/room", tags=["room"])


@router.get("/by-qr/{qr_code}")
async def get_room_by_qr(
        qr_code: str,
        db: AsyncSession = Depends(get_session)
):
    """Получить комнату по QR коду"""
    room_repo = RoomRepository(db)
    room = await room_repo.get_by_qr_code(qr_code)

    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    return {"room_id": room.id, "qr_code": room.qr_code}


@router.get("/{room_id}/orders")
async def get_room_orders(
        room_id: int,
        limit: int = 50,
        db: AsyncSession = Depends(get_session)
):
    """Получить историю заказов комнаты"""
    order_repo = OrderRepository(OrderModel, db)

    # Получаем все заказы комнаты
    all_orders = await order_repo.get_by_room_id(room_id)

    # Сортируем по дате (новые сверху) и ограничиваем
    all_orders.sort(key=lambda x: x.created_at, reverse=True)
    all_orders = all_orders[:limit]

    return {
        "room_id": room_id,
        "total": len(all_orders),
        "orders": [
            {
                "order_id": o.id,
                "status": o.status,
                "total_price": o.total_price,
                "created_at": o.created_at.isoformat() if o.created_at else "",
                "is_active": o.status not in ["completed"]
            }
            for o in all_orders
        ]
    }