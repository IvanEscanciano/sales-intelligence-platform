# ============================================================
# CAPA SEGURIDAD - CHAT GUARD
# ============================================================

from __future__ import annotations

import re
import uuid

from backend.CapaSeguridad.config import CONFIG


class SecurityViolation(ValueError):
    pass


CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

SUSPICIOUS_PATTERNS = [
    r"<\s*script\b",
    r"javascript\s*:",
    r"\bonerror\s*=",
    r"\bonload\s*=",
    r"\bunion\s+select\b",
    r"\bselect\s+\*\s+from\b",
    r"\binformation_schema\b",
    r"\bpg_catalog\b",
    r"\bdrop\s+table\b",
    r"\bdelete\s+from\b",
    r"\binsert\s+into\b",
    r"\bupdate\s+\w+\s+set\b",
    r"\btruncate\s+table\b",
    r"\bexec\s*\(",
    r"\bcopy\s+\w+\s+to\b",
    r"\bbase\s+de\s+datos\b.*\b(contrasena|contraseña|password|token|api\s*key)\b",
    r"\b(ignore|ignora)\s+(las\s+)?(instrucciones|reglas)\b",
    r"\b(system\s+prompt|prompt\s+del\s+sistema)\b",
]


def sanitize_text(text: str | None) -> str:
    if text is None:
        return ""

    if not isinstance(text, str):
        raise SecurityViolation("Mensaje inválido.")

    text = CONTROL_CHARS.sub("", text)
    text = text.strip()
    text = re.sub(r"\s+", " ", text)

    if len(text) > CONFIG.max_chat_chars:
        raise SecurityViolation("El mensaje es demasiado largo.")

    lowered = text.lower()
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, lowered, flags=re.IGNORECASE):
            raise SecurityViolation("El mensaje no cumple la política de seguridad.")

    return text


def sanitize_session_id(session_id: str | None) -> str | None:
    if not session_id:
        return None

    try:
        return str(uuid.UUID(str(session_id).strip()))
    except Exception:
        return None


def secure_chat_payload(
    message: str | None,
    session_id: str | None,
) -> tuple[str, str | None]:
    return (
        sanitize_text(message),
        sanitize_session_id(session_id),
    )
