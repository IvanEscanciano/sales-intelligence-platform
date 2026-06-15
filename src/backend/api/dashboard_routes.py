# ============================================================
# DASHBOARD ROUTES - FASTAPI ONLY
# ============================================================

from fastapi import APIRouter, HTTPException
from typing import Optional

from backend.repositories.leads_repo import (
    get_dashboard_stats,
    get_recent_leads,
    get_leads_by_status_count,
    get_leads_by_status_count_yesterday,
    get_recent_activity,
    get_alerts,
    get_alert_center,
    get_weekly_stats,
    get_user_performance,
)

from backend.repositories.conversations_repo import (
    get_recent_conversations,
)

from backend.repositories.messages_repo import (
    get_recent_messages,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/dashboard",
    tags=["dashboard"]
)


# ============================================================
# HELPERS
# ============================================================

def _safe_list(value):
    if value is None:
        return []

    return value


def _safe_dict(value):
    if value is None:
        return {}

    return value


# ============================================================
# ROUTES
# ============================================================

@router.get("")
def dashboard_home():
    """
    Endpoint principal del dashboard.
    Devuelve la información base que necesita Angular para pintar la pantalla inicial.
    """

    try:
        stats = get_dashboard_stats()
        recent_leads = get_recent_leads()

        return {
            "stats": _safe_dict(stats),
            "recent_leads": _safe_list(recent_leads),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el dashboard: {exc}"
        )


@router.get("/")
def dashboard_home_slash():
    """
    Mismo endpoint que /dashboard, pero aceptando barra final.
    Evita problemas si el frontend llama a /dashboard/.
    """

    return dashboard_home()


@router.get("/recientes")
def dashboard_recent_items():
    """
    Devuelve actividad reciente: leads, conversaciones y mensajes.
    """

    try:
        recent_leads = get_recent_leads(
            10
        )

        recent_conversations = get_recent_conversations(
            10
        )

        recent_messages = get_recent_messages(
            15
        )

        return {
            "recent_leads": _safe_list(recent_leads),
            "recent_conversations": _safe_list(recent_conversations),
            "recent_messages": _safe_list(recent_messages),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar la actividad reciente: {exc}"
        )


@router.get("/lead-stats")
def dashboard_lead_stats():
    """
    Devuelve conteo de leads por estado y comparación con ayer.
    """

    try:
        stats = get_leads_by_status_count()
        yesterday = get_leads_by_status_count_yesterday()

        return {
            "stats": _safe_list(stats),
            "yesterday": _safe_list(yesterday),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar las estadísticas de leads: {exc}"
        )


@router.get("/activity")
def dashboard_activity():
    """
    Devuelve la actividad comercial reciente.
    """

    try:
        activity = get_recent_activity(
            6
        )

        return _safe_list(
            activity
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar la actividad del dashboard: {exc}"
        )


@router.get("/alerts")
def dashboard_alerts():
    """
    Devuelve alertas o avisos relevantes para el dashboard.
    """

    try:
        alerts = get_alerts()

        return _safe_list(
            alerts
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar las alertas: {exc}"
        )


@router.get("/alert-center")
def dashboard_alert_center(user_id: Optional[str] = None):
    """
    Devuelve el centro de alertas accionable para el comercial.
    """

    try:
        return get_alert_center(user_id)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el centro de alertas: {exc}"
        )


@router.get("/weekly-stats")
def dashboard_weekly_stats():
    """
    Devuelve estadísticas semanales para gráficas del dashboard.
    """

    try:
        weekly_stats = get_weekly_stats()

        return _safe_list(
            weekly_stats
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar las estadísticas semanales: {exc}"
        )


@router.get("/user-performance")
def dashboard_user_performance(user_id: Optional[str] = None):
    """
    Rendimiento general del comercial conectado: sus leads asignados por estado.
    """

    try:
        return get_user_performance(user_id)

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el rendimiento del usuario: {exc}"
        )


@router.get("/summary")
def dashboard_summary():
    """
    Endpoint resumen para Angular.
    Agrupa en una sola respuesta los datos más importantes del dashboard.
    """

    try:
        stats = get_dashboard_stats()
        recent_leads = get_recent_leads(10)
        recent_conversations = get_recent_conversations(10)
        recent_messages = get_recent_messages(15)
        lead_stats = get_leads_by_status_count()
        yesterday_stats = get_leads_by_status_count_yesterday()
        activity = get_recent_activity(6)
        alerts = get_alerts()
        weekly_stats = get_weekly_stats()

        return {
            "stats": _safe_dict(stats),
            "recent_leads": _safe_list(recent_leads),
            "recent_conversations": _safe_list(recent_conversations),
            "recent_messages": _safe_list(recent_messages),
            "lead_stats": _safe_list(lead_stats),
            "yesterday_stats": _safe_list(yesterday_stats),
            "activity": _safe_list(activity),
            "alerts": _safe_list(alerts),
            "weekly_stats": _safe_list(weekly_stats),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el resumen del dashboard: {exc}"
        )
