"""Compatibility API for Angular clients.

The previous version duplicated many SQL queries here. The canonical route
logic now lives in focused FastAPI routers, and this module only groups them
under /api for old imports.
"""

from fastapi import APIRouter

from backend.api.auth_routes import router as auth_router
from backend.api.dashboard_routes import router as dashboard_router
from backend.api.doc_routes import router as doc_router
from backend.api.email_routes import router as email_router
from backend.api.frontend_compat_routes import router as frontend_compat_router
from backend.api.leads_routes import router as leads_router
from backend.api.seguimiento_routes import router as seguimiento_router
from backend.api.stats_routes import router as stats_router


router = APIRouter(prefix="/api", tags=["angular-compatibility"])

router.include_router(auth_router)
router.include_router(dashboard_router)
router.include_router(leads_router)
router.include_router(doc_router)
router.include_router(email_router)
router.include_router(seguimiento_router)
router.include_router(stats_router)
router.include_router(frontend_compat_router)
