from fastapi import APIRouter, HTTPException
from backend.repositories.stats_repo import (
    get_stats_overview,
    get_leads_by_status,
    get_leads_by_source,
    get_activities_summary,
)

router = APIRouter(prefix="/stats")


@router.get("/overview")
def stats_overview():
    try:
        return get_stats_overview()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/leads-by-status")
def leads_by_status():
    try:
        return get_leads_by_status() or []
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/leads-by-source")
def leads_by_source():
    try:
        return get_leads_by_source() or []
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/activities-summary")
def activities_summary():
    try:
        return get_activities_summary() or []
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))