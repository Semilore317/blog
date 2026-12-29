from fastapi import APIRouter

from blog_api.core.health import router as health_router

api_router = APIRouter()

api_router.include_router(health_router)
