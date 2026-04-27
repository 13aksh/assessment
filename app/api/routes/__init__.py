from fastapi import APIRouter

from app.api.routes.fetch import router as fetch_router
from app.api.routes.search import router as search_router
from app.api.routes.dictionary import router as dictionary_router

router = APIRouter()
router.include_router(fetch_router)
router.include_router(search_router)
router.include_router(dictionary_router)
