from fastapi import APIRouter, HTTPException
from typing import Optional
from pydantic import BaseModel
from backend.repositories.seguimiento_repo import (
    get_follow_ups_by_lead,
    create_follow_up,
    complete_follow_up,
    update_follow_up,
    delete_follow_up,
)

router = APIRouter()


class FollowUpCreate(BaseModel):
    type: Optional[str] = None          # llamada, reunion, correo, tarea
    title: str
    description: Optional[str] = None
    scheduled_at: str                   # ISO string: "2026-06-10T10:00:00"
    assigned_to: Optional[str] = None   # UUID del usuario
    priority: Optional[str] = 'normal'
    performed_by: Optional[str] = None


class FollowUpUpdate(BaseModel):
    type: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    scheduled_at: Optional[str] = None
    assigned_to: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    performed_by: Optional[str] = None


@router.get("/leads/{id}/follow-ups")
async def get_follow_ups(id: str):
    try:
        return get_follow_ups_by_lead(id) or []
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/leads/{id}/follow-ups")
async def post_follow_up(id: str, payload: FollowUpCreate):
    try:
        result = create_follow_up(id, payload.model_dump())
        if not result:
            raise HTTPException(status_code=500, detail="No se pudo crear el seguimiento")
        return result
    except HTTPException as he:
        raise he
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.patch("/follow-ups/{id}/complete")
async def patch_follow_up_complete(id: str, payload: Optional[FollowUpUpdate] = None):
    try:
        data = payload.model_dump(exclude_unset=True) if payload else {}
        result = complete_follow_up(id, data.get("performed_by"))
        if not result:
            raise HTTPException(status_code=404, detail="Seguimiento no encontrado")
        return result
    except HTTPException as he:
        raise he
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.patch("/follow-ups/{id}")
async def patch_follow_up(id: str, payload: FollowUpUpdate):
    try:
        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise HTTPException(status_code=400, detail="No se ha enviado ningun campo.")

        result = update_follow_up(id, data)
        if not result:
            raise HTTPException(status_code=404, detail="Seguimiento no encontrado")
        return result
    except HTTPException as he:
        raise he
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.delete("/follow-ups/{id}")
async def remove_follow_up(id: str):
    try:
        result = delete_follow_up(id)
        if not result:
            raise HTTPException(status_code=404, detail="Seguimiento no encontrado")
        return {"status": "deleted", "id": id}
    except HTTPException as he:
        raise he
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
