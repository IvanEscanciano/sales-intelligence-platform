from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.auth import hash_password, verify_password
from backend.database.conexion import execute_query, fetch_all, fetch_one
from backend.repositories.conversations_repo import (
    get_recent_conversations,
)
from backend.repositories.leads_repo import (
    get_dashboard_stats,
    get_recent_leads,
)
from backend.repositories.messages_repo import (
    get_recent_messages,
)
from backend.repositories.users_repo import (
    get_user_by_id,
    update_user_by_id,
)


router = APIRouter()


class UserUpdate(BaseModel):
    name: Optional[str] = None
    surname: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class PasswordUpdate(BaseModel):
    old_password: Optional[str] = None
    new_password: str


@router.get("/users/all")
def users_all():
    query = """
        SELECT
            id,
            name,
            surname,
            TRIM(CONCAT_WS(' ', name, surname)) AS display_name,
            email,
            role,
            phone,
            avatar_url,
            active AS is_active
        FROM users
        WHERE active = TRUE
        ORDER BY name ASC, surname ASC
    """
    return fetch_all(query) or []


@router.get("/users/role-counts")
def users_role_counts():
    query = """
        SELECT
            COALESCE(role, 'readonly') AS role,
            COUNT(*) AS count
        FROM users
        GROUP BY COALESCE(role, 'readonly')
        ORDER BY role ASC
    """
    return fetch_all(query) or []


@router.patch("/user/{user_id}")
def update_user_legacy(user_id: str, payload: UserUpdate):
    updated = update_user_by_id(
        user_id,
        payload.model_dump(exclude_none=True),
    )
    return updated


@router.patch("/user/{user_id}/password")
def update_user_password_legacy(user_id: str, payload: PasswordUpdate):
    user = get_user_by_id(user_id)

    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    if len(payload.new_password) < 8:
        raise HTTPException(
            status_code=400,
            detail="La contrasena debe tener al menos 8 caracteres.",
        )

    if payload.old_password and not verify_password(
        payload.old_password,
        user.get("password_hash"),
    ):
        raise HTTPException(
            status_code=401,
            detail="La contrasena actual no es correcta.",
        )

    execute_query(
        """
        UPDATE users
        SET password_hash = %s, updated_at = NOW()
        WHERE id = %s
        """,
        (hash_password(payload.new_password), user_id),
    )

    return {"status": "ok"}


@router.delete("/user/{user_id}")
def delete_user_legacy(user_id: str):
    assigned = fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM leads
        WHERE assigned_to = %s
        """,
        (user_id,),
    )

    if assigned and assigned.get("total", 0) > 0:
        raise HTTPException(
            status_code=409,
            detail=(
                "No se puede eliminar el usuario porque tiene "
                f"{assigned.get('total')} cliente(s) asignado(s)."
            ),
        )

    for statement in [
        "UPDATE follow_up SET assigned_to = NULL WHERE assigned_to = %s",
        "UPDATE conversations SET assigned_to = NULL WHERE assigned_to = %s",
        "UPDATE lead_interactions SET performed_by = NULL WHERE performed_by = %s",
    ]:
        execute_query(statement, (user_id,))

    deleted = fetch_one(
        """
        DELETE FROM users
        WHERE id = %s
        RETURNING id
        """,
        (user_id,),
    )

    if not deleted:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    return {"status": "deleted", "user_id": user_id}


@router.get("/dashboard/stats")
def dashboard_stats_legacy():
    return get_dashboard_stats()


@router.get("/dashboard/recent-leads")
def dashboard_recent_leads_legacy():
    return get_recent_leads(10) or []


@router.get("/dashboard/recent-conversations")
def dashboard_recent_conversations_legacy():
    return get_recent_conversations(10) or []


@router.get("/dashboard/recent-messages")
def dashboard_recent_messages_legacy():
    return get_recent_messages(15) or []
