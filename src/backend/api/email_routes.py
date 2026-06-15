# ============================================================
# EMAIL ROUTES - FASTAPI ONLY
# ============================================================

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from backend.repositories.email_repo import (
    get_emails,
    get_emails_count,
    get_email_by_id,
    get_email_stats,
    create_email,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/emails",
    tags=["emails"]
)


# ============================================================
# SCHEMAS
# ============================================================

class EmailCreate(BaseModel):
    from_address: str
    to_address: str
    cc_address: Optional[str] = None
    subject: str
    body: str
    folder: str = "sent"
    status: str = "sent"


# ============================================================
# HELPERS
# ============================================================

def _safe_list(value):
    if value is None:
        return []

    return value


def _safe_total(value):
    if not value:
        return 0

    if isinstance(value, dict):
        return value.get("total", 0)

    return 0


def _clean_text(value: Optional[str]):
    if value is None:
        return None

    value = str(value).strip()

    if not value:
        return None

    return value


def _validate_email_payload(payload: EmailCreate):
    if not _clean_text(payload.from_address):
        raise HTTPException(
            status_code=400,
            detail="El campo from_address es obligatorio."
        )

    if not _clean_text(payload.to_address):
        raise HTTPException(
            status_code=400,
            detail="El campo to_address es obligatorio."
        )

    if not _clean_text(payload.subject):
        raise HTTPException(
            status_code=400,
            detail="El asunto del correo es obligatorio."
        )

    if not _clean_text(payload.body):
        raise HTTPException(
            status_code=400,
            detail="El cuerpo del correo es obligatorio."
        )


# ============================================================
# ROUTES
# ============================================================

@router.get("/stats")
def email_stats():
    """
    Devuelve estadísticas generales de correos.
    """

    try:
        stats = get_email_stats()

        return stats or {}

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar las estadísticas de correos: {exc}"
        )


@router.get("")
def emails_list(
    folder: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
):
    """
    Lista correos con filtros opcionales.
    """

    try:
        emails = get_emails(
            folder=folder,
            status=status,
            search=search,
            page=page,
            page_size=page_size,
        )

        total_result = get_emails_count(
            folder=folder,
            status=status,
            search=search,
        )

        return {
            "items": _safe_list(emails),
            "total": _safe_total(total_result),
            "page": page,
            "page_size": page_size,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar los correos: {exc}"
        )


@router.post("")
def email_create(
    payload: EmailCreate
):
    """
    Crea un correo en la base de datos.
    De momento registra el correo; no envía correo real salvo que email_repo lo implemente.
    """

    try:
        _validate_email_payload(
            payload
        )

        data = payload.model_dump()

        data["from_address"] = _clean_text(
            data.get("from_address")
        )

        data["to_address"] = _clean_text(
            data.get("to_address")
        )

        data["cc_address"] = _clean_text(
            data.get("cc_address")
        )

        data["subject"] = _clean_text(
            data.get("subject")
        )

        data["body"] = _clean_text(
            data.get("body")
        )

        data["folder"] = _clean_text(
            data.get("folder")
        ) or "sent"

        data["status"] = _clean_text(
            data.get("status")
        ) or "sent"

        result = create_email(
            data
        )

        if not result:
            raise HTTPException(
                status_code=500,
                detail="No se pudo crear el correo."
            )

        return result

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo crear el correo: {exc}"
        )


@router.get("/{email_id}")
def email_detail(
    email_id: str
):
    """
    Devuelve el detalle de un correo concreto.
    """

    try:
        email = get_email_by_id(
            email_id
        )

        if not email:
            raise HTTPException(
                status_code=404,
                detail="Correo no encontrado."
            )

        return email

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo obtener el correo: {exc}"
        )