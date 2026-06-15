# ============================================================
# AUTH ROUTES - FASTAPI ONLY
# ============================================================

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.auth import (
    verify_password,
    hash_password,
)

from backend.repositories.users_repo import (
    get_user_by_email,
    get_user_by_id,
    update_user_by_id,
)

from backend.database.conexion import (
    execute_query,
    fetch_all,
    fetch_one,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)


# ============================================================
# SCHEMAS
# ============================================================

class LoginRequest(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    surname: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


class UserCreate(BaseModel):
    name: str
    surname: Optional[str] = None
    email: str
    password: str
    phone: Optional[str] = None
    role: Optional[str] = "manager"
    is_active: Optional[bool] = True


class PasswordUpdate(BaseModel):
    old_password: Optional[str] = None
    new_password: str


# ============================================================
# HELPERS
# ============================================================

def _build_user_response(user: dict):
    """
    Normaliza la respuesta de usuario para el frontend.
    Evita devolver password_hash u otros campos sensibles.
    """

    if not user:
        return None

    return {
        "id": user.get("id"),
        "name": user.get("name"),
        "surname": user.get("surname"),
        "email": user.get("email"),
        "role": user.get("role"),
        "phone": user.get("phone"),
        "avatar_url": user.get("avatar_url"),
        "is_active": (
            user.get("is_active")
            if "is_active" in user
            else user.get("active", True)
        ),
    }


def _validate_active_user(user: dict):
    """
    Comprueba que el usuario existe y está activo.
    """

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Usuario o contraseña incorrectos."
        )

    active = (
        user.get("is_active")
        if "is_active" in user
        else user.get("active", True)
    )

    if not active:
        raise HTTPException(
            status_code=401,
            detail="Usuario inactivo."
        )


# ============================================================
# AUTH
# ============================================================

@router.post("/login")
def login(payload: LoginRequest):
    """
    Login para Angular/FastAPI.
    Valida email y contraseña contra PostgreSQL.
    """

    try:
        email = payload.email.strip().lower()
        password = payload.password

        if not email or not password:
            raise HTTPException(
                status_code=400,
                detail="Introduce el email y la contraseña."
            )

        user = get_user_by_email(
            email
        )

        _validate_active_user(
            user
        )

        if not verify_password(
            password,
            user.get("password_hash")
        ):
            raise HTTPException(
                status_code=401,
                detail="Usuario o contraseña incorrectos."
            )

        return {
            "status": "ok",
            "authenticated": True,
            "user": _build_user_response(
                user
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo validar el acceso: {exc}"
        )


@router.post("/logout")
def logout():
    """
    Logout lógico para frontend.
    Si más adelante se usa JWT o sesiones reales, aquí se invalidaría el token.
    """

    return {
        "status": "ok",
        "authenticated": False,
        "message": "Sesión cerrada correctamente."
    }


@router.get("/me/{user_id}")
def get_current_user(
    user_id: str
):
    """
    Devuelve los datos del usuario autenticado según su id.
    De momento el frontend debe enviar el user_id guardado tras login.
    """

    try:
        user = get_user_by_id(
            user_id
        )

        if not user:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado."
            )

        return {
            "user": _build_user_response(
                user
            )
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo cargar el usuario: {exc}"
        )


# ============================================================
# USERS
# ============================================================

@router.get("/users")
def list_users():
    """
    Lista usuarios activos para el dashboard Angular.
    """

    try:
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
            ORDER BY name ASC, surname ASC
        """

        users = fetch_all(
            query
        )

        return users or []

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar los usuarios: {exc}"
        )


@router.post("/users")
def create_user(
    payload: UserCreate
):
    """
    Crea un usuario desde el panel de administracion.
    """

    try:
        email = payload.email.strip().lower()
        name = payload.name.strip()

        if not name or not email or not payload.password:
            raise HTTPException(
                status_code=400,
                detail="Nombre, email y contrasena son obligatorios."
            )

        if len(payload.password) < 8:
            raise HTTPException(
                status_code=400,
                detail="La contrasena debe tener al menos 8 caracteres."
            )

        existing = get_user_by_email(
            email
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Ya existe un usuario con ese email."
            )

        created = fetch_one(
            """
            INSERT INTO users (
                id,
                name,
                surname,
                email,
                password_hash,
                role,
                phone,
                active,
                created_at,
                updated_at
            )
            VALUES (
                gen_random_uuid(),
                %s,%s,%s,%s,%s,%s,%s,NOW(),NOW()
            )
            RETURNING
                id,
                name,
                surname,
                email,
                role,
                phone,
                avatar_url,
                active AS is_active
            """,
            (
                name,
                payload.surname or None,
                email,
                hash_password(payload.password),
                payload.role or "manager",
                payload.phone or None,
                payload.is_active if payload.is_active is not None else True,
            )
        )

        return {
            "status": "created",
            "user": _build_user_response(
                created
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo crear el usuario: {exc}"
        )


@router.get("/users/active")
def list_active_users():
    """
    Lista usuarios activos para asignaciones comerciales.
    """

    try:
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

        users = fetch_all(
            query
        )

        return users or []

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar los usuarios activos: {exc}"
        )


@router.get("/users/role-counts")
def role_counts():
    """
    Devuelve conteo de usuarios por rol.
    """

    try:
        query = """
            SELECT
                COALESCE(role, 'readonly') AS role,
                COUNT(*) AS count
            FROM users
            GROUP BY COALESCE(role, 'readonly')
            ORDER BY role ASC
        """

        return fetch_all(
            query
        ) or []

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudieron cargar los roles: {exc}"
        )


@router.patch("/users/{user_id}")
def update_user(
    user_id: str,
    payload: UserUpdate
):
    """
    Actualiza parcialmente un usuario.
    """

    try:
        fields = payload.model_dump(
            exclude_none=True
        )

        if not fields:
            raise HTTPException(
                status_code=400,
                detail="No se ha enviado ningún campo para actualizar."
            )

        updated = update_user_by_id(
            user_id,
            fields
        )

        if not updated:
            raise HTTPException(
                status_code=404,
                detail="Usuario no actualizado."
            )

        return {
            "status": "ok",
            "user": _build_user_response(
                updated
            ),
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo actualizar el usuario: {exc}"
        )


@router.patch("/users/{user_id}/password")
def update_password(
    user_id: str,
    payload: PasswordUpdate
):
    """
    Actualiza la contraseña de un usuario.
    Si old_password viene informado, se valida antes de cambiarla.
    """

    try:
        user = get_user_by_id(
            user_id
        )

        if not user:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado."
            )

        if len(payload.new_password) < 8:
            raise HTTPException(
                status_code=400,
                detail="La contraseña debe tener al menos 8 caracteres."
            )

        if payload.old_password:
            valid_old_password = verify_password(
                payload.old_password,
                user.get("password_hash")
            )

            if not valid_old_password:
                raise HTTPException(
                    status_code=401,
                    detail="La contraseña actual no es correcta."
                )

        new_hash = hash_password(
            payload.new_password
        )

        execute_query(
            """
            UPDATE users
            SET
                password_hash = %s,
                updated_at = NOW()
            WHERE id = %s
            """,
            (
                new_hash,
                user_id
            )
        )

        return {
            "status": "ok",
            "message": "Contraseña actualizada correctamente."
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo actualizar la contraseña: {exc}"
        )


@router.delete("/users/{user_id}")
def delete_user(
    user_id: str
):
    """
    Elimina un usuario.
    Borra definitivamente solo si no tiene clientes asignados.
    """

    try:
        existing_user = get_user_by_id(
            user_id
        )

        if not existing_user:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado."
            )

        assigned = fetch_one(
            """
            SELECT COUNT(*) AS total
            FROM leads
            WHERE assigned_to = %s
            """,
            (
                user_id,
            )
        )

        if assigned and assigned.get("total", 0) > 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar el usuario porque tiene "
                    f"{assigned.get('total')} cliente(s) asignado(s). "
                    "Desasigna o reasigna esos clientes primero."
                )
            )

        execute_query(
            """
            UPDATE follow_up
            SET assigned_to = NULL
            WHERE assigned_to = %s
            """,
            (
                user_id,
            )
        )

        execute_query(
            """
            UPDATE conversations
            SET assigned_to = NULL
            WHERE assigned_to = %s
            """,
            (
                user_id,
            )
        )

        execute_query(
            """
            UPDATE lead_interactions
            SET performed_by = NULL
            WHERE performed_by = %s
            """,
            (
                user_id,
            )
        )

        deleted = fetch_one(
            """
            DELETE FROM users
            WHERE id = %s
            RETURNING id
            """,
            (
                user_id,
            )
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Usuario no encontrado."
            )

        return {
            "status": "deleted",
            "user_id": user_id,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"No se pudo eliminar el usuario: {exc}"
        )
