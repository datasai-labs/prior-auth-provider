from fastapi import APIRouter

from backend.routes.analytics import router as analytics_router
from backend.routes.genie import router as genie_router
from backend.routes.health import router as health_router
from backend.routes.llm import router as llm_router
from backend.routes.ocr import router as ocr_router
from backend.routes.pdf import router as pdf_router
from backend.routes.process import router as process_router

router = APIRouter()
router.include_router(health_router, prefix="/v1")
router.include_router(ocr_router)
router.include_router(genie_router)
router.include_router(llm_router)
router.include_router(pdf_router)
router.include_router(process_router)
router.include_router(analytics_router)
