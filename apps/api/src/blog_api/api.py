from fastapi import APIRouter

from blog_api.core.health import router as health_router
from blog_api.posts.routes import router as posts_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(posts_router)
