# ============================================================
# LEADS ROUTES - FASTAPI ONLY
# ============================================================

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.repositories.leads_repo import (
    create_lead,
    delete_lead_by_id,
    get_all_leads,
    get_lead_by_id,
    update_lead_by_id,
)

from backend.repositories.conversations_repo import (
    get_conversations_by_lead,
)

from backend.repositories.messages_repo import (
    get_messages_by_conversation,
)

from backend.repositories.historial_repo import (
    get_interactions_by_lead,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/leads",
    tags=["leads"]
)


# ============================================================
# SCHEMAS
# ============================================================

class LeadUpdate(BaseModel):
    display_name: Optional[str] = None
    name: Optional[str] = None
    surname: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    lead_type: Optional[str] = None
    course_interests: Optional[list[str]] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    has_gdpr_consent: Optional[bool] = None
    gdpr_consent: Optional[bool] = None
    assigned_to: Optional[str] = None
    metadata: Optional[dict] = None
    performed_by: Optional[str] = None


class LeadCreate(BaseModel):
    display_name: Optional[str] = None
    name: Optional[str] = None
    surname: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    city: Optional[str] = None
    lead_type: Optional[str] = None
    course_interests: Optional[list[str]] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    gdpr_consent: Optional[bool] = None
    assigned_to: Optional[str] = None
    metadata: Optional[dict] = None


# ============================================================
# HELPERS
# ============================================================

def _not_found_lead():
    raise HTTPException(
        status_code=404,
        detail="Lead no encontrado"
    )


def _safe_list(value):
    if value is None:
        return []

    return value


# ============================================================
# ROUTES
# ============================================================

@router.get("")
def list_leads():
    """
    Devuelve todos los leads para el frontend Angular.
    """

    try:
        leads = get_all_leads()

        return _safe_list(
            leads
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el listado de leads: {exc}"
        )


@router.post("")
def create_lead_route(
    payload: LeadCreate
):
    """
    Crea un lead manual desde el panel comercial.
    """

    try:
        fields = payload.model_dump(
            exclude_unset=True
        )

        if fields.get("lead_type") and not fields.get("course_interests"):
            fields["course_interests"] = [fields["lead_type"]]

        if not fields.get("display_name") and not fields.get("name") and not fields.get("email"):
            raise HTTPException(
                status_code=400,
                detail="Indica al menos nombre o email para crear el lead."
            )

        return create_lead(
            fields
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo crear el lead: {exc}"
        )


@router.get("/{lead_id}")
def lead_detail(
    lead_id: str
):
    """
    Devuelve el detalle de un lead concreto.
    """

    try:
        lead = get_lead_by_id(
            lead_id
        )

        if not lead:
            _not_found_lead()

        return lead

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el detalle del lead: {exc}"
        )


@router.patch("/{lead_id}")
def update_lead(
    lead_id: str,
    payload: LeadUpdate
):
    """
    Actualiza parcialmente los datos de un lead.
    """

    try:
        fields = payload.model_dump(
            exclude_unset=True
        )

        if not fields:
            raise HTTPException(
                status_code=400,
                detail="No se ha enviado ningún campo para actualizar."
            )

        updated = update_lead_by_id(
            lead_id,
            fields
        )

        if not updated:
            raise HTTPException(
                status_code=404,
                detail="Lead no actualizado"
            )

        return updated

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo actualizar el lead: {exc}"
        )


@router.delete("/{lead_id}")
def delete_lead(
    lead_id: str
):
    """
    Elimina un lead manual o importado del panel comercial.
    """

    try:
        deleted = delete_lead_by_id(
            lead_id
        )

        if not deleted:
            _not_found_lead()

        return {
            "status": "deleted",
            "lead_id": lead_id,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo eliminar el lead: {exc}"
        )


@router.get("/{lead_id}/conversations")
def lead_conversations(
    lead_id: str
):
    """
    Devuelve las conversaciones asociadas a un lead.
    """

    try:
        lead = get_lead_by_id(
            lead_id
        )

        if not lead:
            _not_found_lead()

        conversations = get_conversations_by_lead(
            lead_id
        )

        return _safe_list(
            conversations
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron obtener las conversaciones del lead: {exc}"
        )


@router.get("/{lead_id}/chat")
def lead_chat(
    lead_id: str
):
    """
    Devuelve las conversaciones del lead con sus mensajes.
    """

    try:
        lead = get_lead_by_id(
            lead_id
        )

        if not lead:
            _not_found_lead()

        conversations = get_conversations_by_lead(
            lead_id
        ) or []

        for conversation in conversations:
            conversation_id = conversation.get(
                "id"
            )

            conversation["messages"] = get_messages_by_conversation(
                conversation_id
            ) or []

        return conversations

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo obtener el historial de chat del lead: {exc}"
        )


@router.get("/{lead_id}/interactions")
def lead_interactions(
    lead_id: str
):
    """
    Devuelve las interacciones comerciales asociadas a un lead.
    """

    try:
        lead = get_lead_by_id(
            lead_id
        )

        if not lead:
            _not_found_lead()

        interactions = get_interactions_by_lead(
            lead_id
        )

        return _safe_list(
            interactions
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron obtener las interacciones del lead: {exc}"
        )
