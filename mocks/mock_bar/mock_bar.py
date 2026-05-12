from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Any
import asyncio
import uuid
import httpx

app = FastAPI(title="Bar Mock Service", port=8001, docs_url='/')

# Хранилище товаров
storage = {
    "пиво": 10,
    "чипсы": 5,
    "вода": 20,
    "кола": 15,
    "вино": 8
}

# Хранилище заказов
orders: Dict[str, Dict] = {}
# Очередь задач
task_queue: List[str] = []


class CreateOrderRequest(BaseModel):
    items: List[Dict[str, Any]]


class UpdateStatusRequest(BaseModel):
    order_id: str
    status: str


class DeleteOrderResponse(BaseModel):
    success: bool
    message: str


# Адрес основного сервиса для вебхуков
MAIN_SERVICE_URL = "http://localhost:8000/internal/update_order_status"


async def simulate_order_processing(order_id: str):
    """Симуляция обработки заказа (запускается в фоне)"""
    # Ждем случайное время от 5 до 15 секунд
    delay = asyncio.sleep(5 + (hash(order_id) % 10))
    await delay

    # Обновляем статус на in_progress
    if order_id in orders:
        orders[order_id]["status"] = "in_progress"
        await send_webhook(order_id, "in_progress")

    # Еще немного ждем
    await asyncio.sleep(3)

    # Завершаем заказ
    if order_id in orders:
        orders[order_id]["status"] = "completed"
        await send_webhook(order_id, "completed")


async def send_webhook(order_id: str, status: str):
    """Отправить вебхук в основной сервис"""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                MAIN_SERVICE_URL,
                json={
                    "order_id": orders[order_id].get("main_order_id", 0),
                    "type": "bar",
                    "external_order_id": order_id,
                    "new_status": status
                },
                timeout=5.0
            )
            print(f"Webhook sent for order {order_id}, status: {status}, response: {response.status_code}")
        except Exception as e:
            print(f"Failed to send webhook: {e}")


@app.get("/storage")
async def get_storage():
    """Получить текущие остатки на складе"""
    return [{"name": name, "quantity": qty} for name, qty in storage.items()]


@app.post("/create_order")
async def create_order(request: CreateOrderRequest, background_tasks: BackgroundTasks):
    """Создать заказ в баре"""
    order_id = str(uuid.uuid4())[:8]

    # Проверяем наличие товаров
    for item in request.items:
        if item["name"] not in storage:
            raise HTTPException(status_code=400, detail=f"Item {item['name']} not found")
        if storage[item["name"]] < item["quantity"]:
            raise HTTPException(status_code=400, detail=f"Not enough {item['name']}")

    # Резервируем товары
    for item in request.items:
        storage[item["name"]] -= item["quantity"]

    # Сохраняем заказ
    orders[order_id] = {
        "items": request.items,
        "status": "pending",
        "main_order_id": 0  # Будет заполнено через вебхук
    }

    # Запускаем обработку в фоне
    background_tasks.add_task(simulate_order_processing, order_id)

    return {"order_id": order_id, "status": "pending"}


@app.post("/update_order_status")
async def update_order_status(request: UpdateStatusRequest):
    """Обновить статус заказа (для тестирования)"""
    if request.order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")

    orders[request.order_id]["status"] = request.status
    return {"success": True}


@app.delete("/order/{order_id}")
async def delete_order(order_id: str):
    """Удалить заказ"""
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")

    # Возвращаем товары на склад
    for item in orders[order_id]["items"]:
        storage[item["name"]] += item["quantity"]

    del orders[order_id]
    return DeleteOrderResponse(success=True, message="Order deleted")


@app.post("/update_main_order_id")
async def update_main_order_id(request: dict):
    order_id = request.get("order_id")
    main_order_id = request.get("main_order_id")

    if order_id in orders:
        orders[order_id]["main_order_id"] = main_order_id
        print(f"✅ Linked {order_id} -> main_order_id={main_order_id}")
        return {"success": True}

    return {"success": False, "error": "Order not found"}

@app.get("/orders")
async def list_orders():
    """Получить список всех заказов"""
    return orders


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)