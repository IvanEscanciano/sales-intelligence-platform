# ============================================================
# AUTH - SALESINTELLIGENCEPLATFORM
# FRAMEWORK-NEUTRAL AUTH HELPERS
# ============================================================

import os
import hmac
import base64
import hashlib
from functools import wraps
from urllib.parse import urlparse, urljoin


# ============================================================
# CONFIG
# ============================================================

PBKDF2_ALGORITHM = "sha256"
PBKDF2_ITERATIONS = 260000
SALT_BYTES = 16


# ============================================================
# OPTIONAL DEPENDENCIES
# ============================================================

try:
    from werkzeug.security import (
        generate_password_hash as werkzeug_generate_password_hash,
        check_password_hash as werkzeug_check_password_hash,
    )

except Exception:
    werkzeug_generate_password_hash = None
    werkzeug_check_password_hash = None


try:
    import bcrypt

except Exception:
    bcrypt = None


# ============================================================
# PASSWORD HASHING
# ============================================================

def hash_password(password: str) -> str:
    """
    Genera un hash seguro de contraseña.

    Prioridad:
    1. Werkzeug si está disponible, para mantener compatibilidad con el sistema anterior.
    2. PBKDF2 propio si Werkzeug no está instalado.

    Devuelve siempre un string almacenable en PostgreSQL.
    """

    if not password:
        raise ValueError(
            "La contraseña no puede estar vacía."
        )

    password = str(password)

    if werkzeug_generate_password_hash:
        return werkzeug_generate_password_hash(
            password
        )

    salt = os.urandom(
        SALT_BYTES
    )

    derived_key = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )

    salt_b64 = base64.b64encode(
        salt
    ).decode("utf-8")

    key_b64 = base64.b64encode(
        derived_key
    ).decode("utf-8")

    return (
        f"pbkdf2_{PBKDF2_ALGORITHM}"
        f"${PBKDF2_ITERATIONS}"
        f"${salt_b64}"
        f"${key_b64}"
    )


def verify_password(
    password: str,
    password_hash: str
) -> bool:
    """
    Verifica una contraseña contra un hash almacenado.

    Soporta:
    - Hashes de Werkzeug.
    - Hashes bcrypt.
    - Hashes PBKDF2 propios.
    - Comparación directa solo como fallback para entornos de prueba antiguos.
    """

    if not password or not password_hash:
        return False

    password = str(password)
    password_hash = str(password_hash)

    # ========================================================
    # WERKZEUG
    # ========================================================

    if werkzeug_check_password_hash:
        try:
            if werkzeug_check_password_hash(
                password_hash,
                password
            ):
                return True

        except Exception:
            pass

    # ========================================================
    # BCRYPT
    # ========================================================

    if bcrypt:
        try:
            if password_hash.startswith(
                "$2a$"
            ) or password_hash.startswith(
                "$2b$"
            ) or password_hash.startswith(
                "$2y$"
            ):
                return bcrypt.checkpw(
                    password.encode("utf-8"),
                    password_hash.encode("utf-8")
                )

        except Exception:
            pass

    # ========================================================
    # PBKDF2 PROPIO
    # ========================================================

    try:
        if password_hash.startswith(
            "pbkdf2_"
        ):
            parts = password_hash.split("$")

            if len(parts) != 4:
                return False

            algorithm_part = parts[0]
            iterations_part = parts[1]
            salt_part = parts[2]
            key_part = parts[3]

            algorithm = algorithm_part.replace(
                "pbkdf2_",
                ""
            )

            iterations = int(
                iterations_part
            )

            salt = base64.b64decode(
                salt_part.encode("utf-8")
            )

            expected_key = base64.b64decode(
                key_part.encode("utf-8")
            )

            derived_key = hashlib.pbkdf2_hmac(
                algorithm,
                password.encode("utf-8"),
                salt,
                iterations,
            )

            return hmac.compare_digest(
                derived_key,
                expected_key
            )

    except Exception:
        pass

    # ========================================================
    # FALLBACK LEGACY / TESTING
    # ========================================================
    # Solo sirve para bases de datos antiguas de prueba donde
    # se hubiera guardado la contraseña sin hashear.

    try:
        return hmac.compare_digest(
            password,
            password_hash
        )

    except Exception:
        return False


# ============================================================
# USER HELPERS
# ============================================================

def normalize_email(
    email: str
) -> str:
    """
    Normaliza un email para login y búsquedas.
    """

    if not email:
        return ""

    return str(
        email
    ).strip().lower()


def user_is_active(
    user: dict
) -> bool:
    """
    Comprueba si un usuario está activo.
    Compatible con claves is_active y active.
    """

    if not user:
        return False

    if "is_active" in user:
        return bool(
            user.get("is_active")
        )

    if "active" in user:
        return bool(
            user.get("active")
        )

    return True


def build_public_user(
    user: dict
) -> dict | None:
    """
    Limpia el usuario para no devolver password_hash al frontend.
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
        "is_active": user_is_active(
            user
        ),
    }


# ============================================================
# SAFE REDIRECT - LEGACY FLASK COMPATIBILITY
# ============================================================

def is_safe_redirect_target(
    target: str,
    host_url: str | None = None
) -> bool:
    """
    Comprueba si una redirección es segura.

    Se mantiene por compatibilidad con el antiguo auth_flask_routes.py.
    En la arquitectura nueva FastAPI + Angular no debería ser necesario.
    """

    if not target:
        return False

    try:
        if host_url is None:
            host_url = "http://127.0.0.1:5000"

        ref_url = urlparse(
            host_url
        )

        test_url = urlparse(
            urljoin(
                host_url,
                target
            )
        )

        return (
            test_url.scheme in (
                "http",
                "https"
            )
            and ref_url.netloc == test_url.netloc
        )

    except Exception:
        return False


# ============================================================
# LOGIN REQUIRED - LEGACY FLASK COMPATIBILITY
# ============================================================

def login_required(
    view_function
):
    """
    Decorador legacy para evitar romper archivos Flask antiguos.

    En la arquitectura nueva no se usa porque la autenticación se hace
    desde Angular contra endpoints FastAPI.

    Si Flask está instalado y existe sesión, funciona como protección básica.
    Si Flask no está disponible, deja pasar la función para no romper imports.
    """

    @wraps(view_function)
    def wrapper(
        *args,
        **kwargs
    ):
        try:
            from flask import (
                redirect,
                request,
                session,
                url_for,
            )

            if not session.get(
                "user_id"
            ):
                return redirect(
                    url_for(
                        "auth.login",
                        next=request.path
                    )
                )

        except Exception:
            pass

        return view_function(
            *args,
            **kwargs
        )

    return wrapper


# ============================================================
# ROLE HELPERS
# ============================================================

def has_role(
    user: dict,
    allowed_roles: list[str]
) -> bool:
    """
    Comprueba si un usuario tiene alguno de los roles permitidos.
    """

    if not user:
        return False

    role = user.get(
        "role"
    )

    if not role:
        return False

    return role in allowed_roles


def is_admin(
    user: dict
) -> bool:
    """
    Comprueba si el usuario tiene rol admin.
    """

    return has_role(
        user,
        [
            "admin",
            "administrator",
            "superadmin"
        ]
    )


def is_commercial(
    user: dict
) -> bool:
    """
    Comprueba si el usuario tiene rol comercial.
    """

    return has_role(
        user,
        [
            "commercial",
            "comercial",
            "sales",
            "admin",
            "administrator",
            "superadmin"
        ]
    )
