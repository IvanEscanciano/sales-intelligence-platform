# ============================================================
# INPUT PROCESSING V8 - CLEAN MULTIAGENT ENTRYPOINT
# ============================================================

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel
from typing import Dict
from datetime import datetime
import uuid
import re

# ============================================================
# ORCHESTRATOR
# ============================================================

from backend.services.agents.orchestrator import (
    procesar_mensaje
)

# ============================================================
# OUTPUT PROCESSING
# ============================================================

from backend.output_processing import (
    construir_output
)

from backend.CapaSeguridad import (
    SecurityViolation,
    clear_session_cookie,
    secure_chat_payload,
    set_session_cookie,
)

from backend.CapaSeguridad.config import CONFIG

# ============================================================
# ROUTER
# ============================================================

router = APIRouter()

# ============================================================
# SESIONES
# ============================================================

SESIONES: Dict = {}

# ============================================================
# MENSAJES INVÁLIDOS
# ============================================================

MENSAJES_INVALIDOS = [

    "",
    " ",
    ".",
    "..",
    "...",
    "-",
    "_"
]

# ============================================================
# REQUEST
# ============================================================

class ChatRequest(
    BaseModel
):

    message: str

    session_id: str | None = None

# ============================================================
# HELPERS
# ============================================================

def limpiar_texto(
    texto: str
):

    if not texto:
        return ""

    texto = texto.strip()

    texto = re.sub(
        r"\s+",
        " ",
        texto
    )

    return texto

# ============================================================
# NORMALIZAR
# ============================================================

def normalizar(
    texto: str
):

    return limpiar_texto(
        texto
    ).lower()

# ============================================================
# VALIDACIÓN
# ============================================================

def mensaje_invalido(
    texto: str
):

    if not texto:
        return True

    if texto in MENSAJES_INVALIDOS:
        return True

    return False

# ============================================================
# USER PROFILE
# ============================================================

def crear_user_profile():

    return {

        "nombre": None,

        "apellidos": None,

        "email": None,

        "telefono": None,

        "localidad": None
    }

# ============================================================
# LEAD PROFILE
# ============================================================

def crear_lead_profile():

    return {

        "score": 0,

        "lead_level": "cold",

        "conversation_stage": "exploration",

        "commercial_stage": "exploration",

        "engagement_level": "low",

        "commercial_urgency": "low",

        "topics_detected": [],

        "commercial_interest": [],

        "flags": {

            "activar_comercial": False,

            "activar_datos": False
        },

        "conversation_memory": {

            "greeting_sent": False,

            "commercial_hook_sent": False,

            "last_topic": None,

            "last_user_message": None,

            "last_response": None
        }
    }

# ============================================================
# DATA STATE
# ============================================================

def crear_data_state():

    return {

        "active": False,

        "finished": False,

        "current_field": None,

        "imported": False,

        # Indica si ya se ha enviado el mensaje de cierre definitivo
        # tras la captura de datos. Se utiliza para evitar reactivar
        # la conversación una vez concluida. El orquestador se
        # encargará de respetar este flag.
        "closing_sent": False
    }

# ============================================================
# CONTEXTO BASE
# ============================================================

def crear_contexto_base():

    return {

        # ====================================================
        # SESSION
        # ====================================================

        "session": {

            "user_profile": (
                crear_user_profile()
            ),

            "lead_profile": (
                crear_lead_profile()
            )
        },

        # ====================================================
        # CHAT
        # ====================================================

        "history": [],

        "mode": "conversation",

        "input": "",

        "response": "",

        # ====================================================
        # AGENTS
        # ====================================================

        "active_agents": [],

        "agent_outputs": [],

        # ====================================================
        # DATA
        # ====================================================

        "data_state": (
            crear_data_state()
        ),

        # ====================================================
        # RAG
        # ====================================================

        "rag_chunks": []
    }

# ============================================================
# ERROR RESPONSE
# ============================================================

def construir_error():

    return {

        "success": False,

        "response": (

            "Ahora mismo estoy teniendo "
            "un pequeño problema técnico 😅"
        ),

        "status": "error",

        "metadata": {

            "timestamp": (

                datetime.utcnow()
                .isoformat()
            ),

            "source": "input_processing"
        }
    }

# ============================================================
# CHAT ENDPOINT
# ============================================================

@router.post("/api/chat")
@router.post("/chat")

async def chat_endpoint(
    request: ChatRequest,
    http_request: Request,
    http_response: Response
):

    try:

        # ====================================================
        # INPUT
        # ====================================================

        raw_session_id = (
            request.session_id
            or http_request.cookies.get(
                CONFIG.cookie_name,
                ""
            )
        )

        texto_usuario, session_id = secure_chat_payload(
            request.message,
            raw_session_id
        )

        if not session_id:

            session_id = str(
                uuid.uuid4()
            )

        # ====================================================
        # VALIDACIÓN
        # ====================================================

        if mensaje_invalido(
            texto_usuario
        ):

            set_session_cookie(
                http_response,
                session_id
            )

            return {

                "success": True,

                "response": (
                    "¿Sobre qué te gustaría "
                    "informarte? 😊"
                ),

                "status": "success",

                "session_id": (

                    session_id
                )
            }

        # ====================================================
        # CREAR SESIÓN
        # ====================================================

        if session_id not in SESIONES:

            SESIONES[
                session_id
            ] = crear_contexto_base()

        # ====================================================
        # CONTEXTO
        # ====================================================

        contexto = SESIONES[
            session_id
        ]

        # ====================================================
        # IDS
        # ====================================================

        contexto["session_id"] = (
            session_id
        )

        if not contexto.get(
            "conversation_id"
        ):

            contexto["conversation_id"] = (

                str(uuid.uuid4())
            )

        # ====================================================
        # INPUT
        # ====================================================

        contexto["input"] = (
            texto_usuario
        )

        # ====================================================
        # RESET AGENTS
        # ====================================================

        contexto["active_agents"] = []

        contexto["agent_outputs"] = []

        # ====================================================
        # ORCHESTRATOR
        # ====================================================

        resultado = procesar_mensaje(
            contexto
        )

        # ====================================================
        # SAVE SESSION
        # ====================================================

        # ====================================================
        # OUTPUT PROCESSING
        # ====================================================

        output = construir_output(
            resultado
        )

        if output.get("close_chat"):

            SESIONES.pop(
                session_id,
                None
            )

            clear_session_cookie(
                http_response
            )

        else:

            set_session_cookie(
                http_response,
                session_id
            )

            SESIONES[
                session_id
            ] = resultado

        return output

    except SecurityViolation:

        http_response.status_code = 400

        return {

            "success": False,

            "response": (
                "No puedo procesar ese mensaje por seguridad."
            ),

            "status": "security_error",

            "metadata": {

                "timestamp": (

                    datetime.utcnow()
                    .isoformat()
                ),

                "source": "capa_seguridad"
            }
        }

    except Exception as e:

        print(
            "\n❌ ERROR INPUT PROCESSING"
        )

        print(str(e))

        return construir_error()
