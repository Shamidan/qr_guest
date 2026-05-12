from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional, List

from src.infrastructure.db.models import Room


class RoomRepository:
    """Репозиторий для работы с комнатами"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, room_id: int, qr_code: str) -> Room:
        """Создать новую комнату"""
        room = Room(id=room_id, qr_code=qr_code)
        self.session.add(room)
        await self.session.flush()
        return room

    async def get_by_id(self, room_id: int) -> Optional[Room]:
        """Получить комнату по ID"""
        result = await self.session.execute(
            select(Room).where(Room.id == room_id)
        )
        return result.scalar_one_or_none()

    async def get_by_qr_code(self, qr_code: str) -> Optional[Room]:
        """Получить комнату по QR коду"""
        result = await self.session.execute(
            select(Room).where(Room.qr_code == qr_code)
        )
        return result.scalar_one_or_none()

    async def get_all(self) -> List[Room]:
        """Получить все комнаты"""
        result = await self.session.execute(select(Room))
        return result.scalars().all()

    async def delete(self, room_id: int) -> bool:
        """Удалить комнату"""
        room = await self.get_by_id(room_id)
        if room:
            await self.session.delete(room)
            await self.session.flush()
            return True
        return False