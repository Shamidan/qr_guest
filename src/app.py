from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.settings import settings
from src.api.routes import router_menu, router_orders, router_webhooks, router_room
from src.infrastructure.db import models
from src.infrastructure.db.session_maker import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan контекст для управления жизненным циклом приложения"""
    # Startup: создаем таблицы в БД
    async with engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)

    # Инициализируем комнаты (для теста создадим несколько)
    async with engine.begin() as conn:
        from sqlalchemy import text
        # Проверяем, есть ли уже комнаты
        result = await conn.execute(text("SELECT COUNT(*) FROM rooms"))
        count = result.scalar()

        if count == 0:
            # Создаем тестовые комнаты
            await conn.execute(
                text("INSERT INTO rooms (id, qr_code) VALUES (101, 'qr_101'), (102, 'qr_102'), (103, 'qr_103')")
            )
            print("Test rooms created: 101, 102, 103")

    yield

    # Shutdown: закрываем соединения
    await engine.dispose()


def create_app() -> FastAPI:
    """Фабрика создания приложения"""
    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
        lifespan=lifespan
    )

    # Добавляем CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Для разработки разрешаем все источники
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Регистрируем роутеры
    app.include_router(router_menu.router)
    app.include_router(router_orders.router)
    app.include_router(router_webhooks.router)
    app.include_router(router_room.router)  # Добавляем router_room

    @app.get("/health")
    async def health_check():
        return {"status": "ok", "service": settings.APP_NAME}

    return app


# Создаем экземпляр приложения
app = create_app()

# Для запуска через uvicorn:
# uvicorn src.app:app --reload --port 8000
# uvicorn src.app:app --port 8000