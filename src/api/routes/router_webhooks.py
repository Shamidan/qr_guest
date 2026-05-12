from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.shemas.webhook_schemas import (
    WebhookUpdateRequest,
    WebhookUpdateResponse
)
from src.core.services.webhook_service import WebhookService
from src.infrastructure.db.session_maker import get_session

router = APIRouter(prefix="/internal", tags=["internal"])


async def get_webhook_service(
    db: AsyncSession = Depends(get_session)
) -> WebhookService:
    """Dependency injection для WebhookService"""
    return WebhookService(db)


@router.post("/update_order_status", response_model=WebhookUpdateResponse)
async def update_order_status(
    request: WebhookUpdateRequest,
    background_tasks: BackgroundTasks,
    webhook_service: WebhookService = Depends(get_webhook_service)
):
    """
    Вебхук для обновления статуса заказа от мок-сервисов
    """
    try:
        # Можно добавить в background tasks, чтобы не блокировать ответ моку
        background_tasks.add_task(
            webhook_service.process_status_update,
            order_id=request.order_id,
            service_type=request.type,
            external_order_id=request.external_order_id,
            new_status=request.new_status
        )
        return WebhookUpdateResponse(success=True, message="Update queued")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))