from fastapi import APIRouter, Depends, HTTPException
from typing import List, Dict, Any

from src.infrastructure.client.bar_client import bar_client
from src.core.services.menu_service import MenuService
from src.infrastructure.client.service_client import ServiceClient

router = APIRouter(prefix="/menu", tags=["menu"])


def get_menu_service() -> MenuService:
    """Dependency injection для MenuService"""
    return MenuService(bar_client)


@router.get("/bar")
async def get_bar_menu(
        menu_service: MenuService = Depends(get_menu_service)
) -> List[Dict[str, Any]]:
    """
    Получить меню бара (товары на складе)

    Returns:
        Список товаров с их количеством на складе
        Пример: [{"name": "пиво", "quantity": 10}, ...]
    """
    try:
        storage = await menu_service.get_bar_storage()
        return storage
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Bar service unavailable: {str(e)}"
        )

@router.get("/services")
async def get_services_menu(
    service_client: ServiceClient = Depends(lambda: ServiceClient())
):
    """Получить список доступных услуг"""
    try:
        services = await service_client.get_services_list()
        return services
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")