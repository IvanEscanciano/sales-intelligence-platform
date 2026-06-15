# ============================================================
# CAPA SEGURIDAD - CONFIG
# ============================================================

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class SecurityConfig:
    allowed_origins: tuple[str, ...] = (
        "http://127.0.0.1:4200",
        "http://localhost:4200",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    )
    max_request_bytes: int = 64 * 1024
    max_chat_chars: int = 1500
    rate_limit_window_seconds: int = 60
    rate_limit_default: int = 180
    rate_limit_chat: int = 45
    cookie_name: str = "dq_connect_session_id"

    @property
    def cookie_secure(self) -> bool:
        return os.getenv("DQ_COOKIE_SECURE", "false").lower() == "true"


CONFIG = SecurityConfig()
