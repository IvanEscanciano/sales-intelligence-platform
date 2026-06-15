# ============================================================
# MAIN - SALESINTELLIGENCEPLATFORM BACKEND
# FASTAPI ONLY
# ============================================================

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.CapaSeguridad import add_security_layer
from backend.CapaSeguridad.config import CONFIG

# ============================================================
# APP
# ============================================================

app = FastAPI(
    title="SalesIntelligencePlatform API",
    description=(
        "Backend principal de SalesIntelligencePlatform. "
        "Gestiona chatbot, autenticación, leads, dashboard, "
        "documentos, emails, estadísticas y seguimiento."
    ),
    version="1.0.0",
)

add_security_layer(app)


# ============================================================
# PATHS
# ============================================================

BACKEND_ROOT = Path(__file__).resolve().parent
STATIC_ROOT = BACKEND_ROOT / "static"
AVATARS_ROOT = STATIC_ROOT / "avatars"


# ============================================================
# STATIC DIRECTORIES
# ============================================================

STATIC_ROOT.mkdir(
    parents=True,
    exist_ok=True
)

AVATARS_ROOT.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CONFIG.allowed_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# STATIC FILES
# ============================================================

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_ROOT)),
    name="static"
)


# ============================================================
# ROUTERS
# ============================================================

from backend.api.input_processing import router as chat_router
from backend.api.auth_routes import router as auth_router
from backend.api.avatar_routes import router as avatar_router
from backend.api.doc_routes import router as doc_router
from backend.api.email_routes import router as email_router
from backend.api.seguimiento_routes import router as seguimiento_router
from backend.api.stats_routes import router as stats_router
from backend.api.frontend_compat_routes import router as frontend_compat_router
from backend.database.compat import ensure_schema_compatibility

# Estos dos archivos los vamos a transformar en los siguientes pasos.
# Deben quedar como routers FastAPI puros, sin Flask.
from backend.api.dashboard_routes import router as dashboard_router
from backend.api.leads_routes import router as leads_router


# ============================================================
# INCLUDE ROUTERS
# ============================================================

app.include_router(
    chat_router,
    tags=["chat"]
)

app.include_router(
    auth_router,
    tags=["auth"]
)

app.include_router(
    avatar_router,
    tags=["avatar"]
)

app.include_router(
    dashboard_router,
    tags=["dashboard"]
)

app.include_router(
    leads_router,
    tags=["leads"]
)

app.include_router(
    doc_router,
    tags=["documents"]
)

app.include_router(
    email_router,
    tags=["emails"]
)

app.include_router(
    seguimiento_router,
    tags=["seguimiento"]
)

app.include_router(
    stats_router,
    tags=["stats"]
)

app.include_router(auth_router, prefix="/api", tags=["auth-api"])
app.include_router(avatar_router, prefix="/api", tags=["avatar-api"])
app.include_router(dashboard_router, prefix="/api", tags=["dashboard-api"])
app.include_router(leads_router, prefix="/api", tags=["leads-api"])
app.include_router(doc_router, prefix="/api", tags=["documents-api"])
app.include_router(email_router, prefix="/api", tags=["emails-api"])
app.include_router(seguimiento_router, prefix="/api", tags=["seguimiento-api"])
app.include_router(stats_router, prefix="/api", tags=["stats-api"])

app.include_router(
    frontend_compat_router,
    tags=["frontend-compat"]
)

app.include_router(
    frontend_compat_router,
    prefix="/api",
    tags=["frontend-compat-api"]
)


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/")
def root():
    return {
        "status": "ok",
        "service": "SalesIntelligencePlatform API",
        "framework": "FastAPI",
        "flask": "disabled",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "backend": "running",
        "framework": "FastAPI",
    }


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def startup_event():
    ensure_schema_compatibility()

    print("\n===================================")
    print("SALESINTELLIGENCEPLATFORM BACKEND INICIADO")
    print("===================================")
    print("FastAPI activo")
    print("Flask desactivado")
    print("CORS configurado para Angular")
    print("Rutas API registradas")
    print("===================================\n")
