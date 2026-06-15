# ============================================================
# CAPA SEGURIDAD - COOKIES
# ============================================================

from fastapi import Response

from backend.CapaSeguridad.config import CONFIG


def set_session_cookie(
    response: Response,
    session_id: str,
) -> None:
    response.set_cookie(
        key=CONFIG.cookie_name,
        value=session_id,
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        secure=CONFIG.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(
    response: Response,
) -> None:
    response.delete_cookie(
        key=CONFIG.cookie_name,
        samesite="lax",
        path="/",
    )
