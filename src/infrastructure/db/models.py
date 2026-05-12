from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

Base = declarative_base()


class OrderStatus(str, enum.Enum):
    CREATED = "created"
    AWAIT = "await"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class Room(Base):
    __tablename__ = "rooms"

    id = Column(Integer, primary_key=True, autoincrement=False)  # номер комнаты
    qr_code = Column(String, unique=True, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False)
    status = Column(Enum(OrderStatus), default=OrderStatus.CREATED, nullable=False)
    total_price = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Связь с подзаказами (каскадное удаление)
    bar_orders = relationship("OrderBar", back_populates="order", cascade="all, delete-orphan")
    service_orders = relationship("OrderService", back_populates="order", cascade="all, delete-orphan")


class OrderBar(Base):
    __tablename__ = "order_bars"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    bar_order_id = Column(String, nullable=False)  # ID заказа в мок-сервисе бара
    items = Column(JSON, nullable=False)  # [{"name": "пиво", "quantity": 2, "price": 150}]
    status = Column(String, default="pending")  # pending, in_progress, completed

    order = relationship("Order", back_populates="bar_orders")


class OrderService(Base):
    __tablename__ = "order_services"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    service_name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    status = Column(String, default="pending")  # <-- добавить это поле
    service_order_id = Column(String, nullable=True)  # <-- добавить ID из мок-сервиса

    order = relationship("Order", back_populates="service_orders")