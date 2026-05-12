from fastapi import FastAPI, HTTPException, BackgroundTasks
from typing import List, Dict, Any
import asyncio
import uuid
import httpx
from pydantic import BaseModel

app = FastAPI(title="Service Mock", port=8002, docs_url='/')

# Список доступных услуг
SERVICES = {
    "уборка": 500,
    "массаж": 2000,
    "доставка_чая": 150,
    "глажка": 300,
    "будильник": 0
}

# Хранилище заказов
orders: Dict[str, Dict] = {}

MAIN_SERVICE_URL = "http://localhost:8000/internal/update_order_status"


class CreateServiceOrderRequest(BaseModel):
    service_name: str
    room_id: int


async def simulate_service_execution(order_id: str, service_name: str):
    """Симуляция выполнения услуги"""
    # Случайное время от 3 до 20 секунд
    delay = 3 + (hash(order_id) % 17)
    await asyncio.sleep(delay)

    # Завершаем выполнение
    if order_id in orders:
        orders[order_id]["status"] = "completed"
        await send_webhook(order_id, "completed")


async def send_webhook(order_id: str, status: str):
    """Отправить вебхук в основной сервис"""
    if order_id not in orders:
        print(f"❌ Service order {order_id} not found")
        return

    main_order_id = orders[order_id].get("main_order_id")

    if not main_order_id or main_order_id == 0:
        print(f"⚠️ Service mock: main_order_id is {main_order_id} for {order_id}, skipping webhook")
        return

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                MAIN_SERVICE_URL,
                json={
                    "order_id": main_order_id,
                    "type": "service",
                    "external_order_id": order_id,
                    "new_status": status
                },
                timeout=5.0
            )
            print(f"✅ Service webhook sent for {order_id}, main_order={main_order_id}, status={response.status_code}")
        except Exception as e:
            print(f"❌ Service webhook failed: {e}")


@app.get("/services")
async def get_services():
    """Получить список доступных услуг"""
    return [{"name": name, "price": price} for name, price in SERVICES.items()]


@app.post("/create_order")
async def create_order(request: CreateServiceOrderRequest, background_tasks: BackgroundTasks):
    """Создать заказ на услугу"""
    if request.service_name not in SERVICES:
        raise HTTPException(status_code=400, detail=f"Service {request.service_name} not found")

    order_id = str(uuid.uuid4())[:8]

    orders[order_id] = {
        "service_name": request.service_name,
        "room_id": request.room_id,
        "status": "pending",
        "main_order_id": 0,
        "price": SERVICES[request.service_name]
    }

    # Запускаем выполнение в фоне
    background_tasks.add_task(
        simulate_service_execution,
        order_id,
        request.service_name
    )

    return {
        "order_id": order_id,
        "status": "pending",
        "price": SERVICES[request.service_name]
    }


@app.delete("/order/{order_id}")
async def delete_order(order_id: str):
    """Удалить заказ на услугу"""
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")

    # Проверяем, можно ли отменить
    if orders[order_id]["status"] == "completed":
        raise HTTPException(status_code=400, detail="Cannot delete completed order")

    del orders[order_id]
    return {"success": True, "message": "Order deleted"}


@app.get("/orders")
async def list_orders():
    """Получить список всех заказов"""
    return orders




class UpdateMainOrderIdRequest(BaseModel):
    order_id: str
    main_order_id: int



@app.post("/update_main_order_id")
async def update_main_order_id(request: UpdateMainOrderIdRequest):
    """Обновить main_order_id после создания заказа в основном сервисе"""
    order_id = request.order_id
    main_order_id = request.main_order_id

    print(f"📝 Service mock: updating {order_id} -> main_order_id={main_order_id}")

    if order_id not in orders:
        print(f"❌ Order {order_id} not found")
        return {"success": False, "error": "Order not found"}

    orders[order_id]["main_order_id"] = main_order_id
    print(f"✅ Service mock: linked {order_id} -> {main_order_id}")

    return {"success": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)