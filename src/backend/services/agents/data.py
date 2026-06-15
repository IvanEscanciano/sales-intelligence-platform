# ============================================================
# DATA AGENT V14 - REAL LEAD CAPTURE SYSTEM
# ============================================================

from typing import Dict
import re

from backend.services.agents.conversation_policy import (
    debe_iniciar_captura,
    es_aplazamiento_datos,
)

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

def normalizar(
    texto: str
):

    return limpiar_texto(
        texto
    ).lower()

# ============================================================
# VALIDACIONES
# ============================================================

def validar_email(
    email: str
):

    pattern = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"

    return bool(
        re.match(
            pattern,
            email
        )
    )

def validar_telefono(
    telefono: str
):

    numeros = re.sub(
        r"\D",
        "",
        telefono
    )

    return len(numeros) >= 9

# ============================================================
# RESET COMMANDS
# ============================================================

RESET_COMMANDS = [

    "reinicia",
    "reiniciar",
    "cancelar",
    "empezar otra vez",
    "volver a empezar",
    "stop"
]

# ============================================================
# CAMPOS
# ============================================================

FIELDS = [

    "nombre",
    "apellidos",
    "email",
    "telefono",
    "localidad"
]

# ============================================================
# MENSAJES
# ============================================================

PREGUNTAS = {

    "nombre": (
        "¿Cómo te llamas?"
    ),

    "apellidos": (
        "¿Y tus apellidos?"
    ),

    "email": (
        "¿Qué email prefieres usar?"
    ),

    "telefono": (
        "¿Y tu número de teléfono?"
    ),

    "localidad": (
        "¿Desde qué ciudad o zona nos escribes?"
    )
}

# ============================================================
# HELPERS
# ============================================================

def extraer_nombre(
    texto: str
):

    texto = limpiar_texto(
        texto
    )

    if "@" in texto:
        return None

    if any(

        x.isdigit()

        for x in texto
    ):

        return None

    palabras = texto.split()

    if len(palabras) > 3:
        return None

    return texto.title()

# ============================================================
# RESET
# ============================================================

def reset_data_state(
    contexto: Dict
):

    contexto["data_state"] = {

        "active": False,

        "finished": False,

        "current_field": None,

        "imported": False,

        # Indica si ya se ha enviado un mensaje de cierre tras la captura
        # completa de los datos. Se utiliza en el orquestador para evitar
        # continuar la conversación una vez finalizado el registro.
        "closing_sent": False
    }

    contexto["session"][
        "user_profile"
    ] = {

        "nombre": None,

        "apellidos": None,

        "email": None,

        "telefono": None,

        "localidad": None
    }

# ============================================================
# RESET DETECTION
# ============================================================

def detectar_reset(
    texto: str
):

    texto = normalizar(
        texto
    )

    for cmd in RESET_COMMANDS:

        if cmd in texto:
            return True

    return False

# ============================================================
# START DETECTION
# ============================================================

def detectar_inicio_captura(
    texto: str,
    contexto: Dict
):

    texto = normalizar(
        texto
    )

    if es_aplazamiento_datos(texto):
        return False

    return debe_iniciar_captura(
        contexto,
        texto
    )

# ============================================================
# SIGUIENTE CAMPO
# ============================================================

def siguiente_campo(
    user_profile: Dict
):

    for field in FIELDS:

        valor = user_profile.get(
            field
        )

        if not valor:

            return field

    return None

# ============================================================
# VALIDAR APELLIDOS
# ============================================================

def apellidos_validos(
    texto: str
):

    texto = limpiar_texto(
        texto
    )

    if len(texto) < 2:
        return False

    if any(

        x.isdigit()

        for x in texto
    ):

        return False

    return True

# ============================================================
# MAIN
# ============================================================

def procesar_datos(
    contexto: Dict
):

    try:

        texto_usuario = limpiar_texto(

            contexto.get(
                "input",
                ""
            )
        )

        texto_normalizado = normalizar(
            texto_usuario
        )

        session = contexto.get(
            "session",
            {}
        )

        user_profile = session.get(
            "user_profile",
            {}
        )

        data_state = contexto.get(
            "data_state",
            {}
        )

        # ====================================================
        # RESET
        # ====================================================

        if detectar_reset(
            texto_normalizado
        ):

            reset_data_state(
                contexto
            )

            return {

                "message": (
                    "Perfecto 😊 "
                    "Empezamos otra vez.\n\n"
                    "¿Cómo te llamas?"
                )
            }

        # ====================================================
        # YA TERMINADO
        # ====================================================

        if data_state.get(
            "finished"
        ):

            return {}

        # ====================================================
        # START CAPTURE
        # ====================================================

        if (

            not data_state.get(
                "active"
            )

            and detectar_inicio_captura(

                texto_usuario,
                contexto
            )
        ):

            data_state["active"] = True

            data_state["finished"] = False

            siguiente = siguiente_campo(
                user_profile
            )

            data_state[
                "current_field"
            ] = siguiente

            # Una vez iniciada la captura de datos, restablece la bandera CTA
            # para que las futuras respuestas afirmativas no vuelvan a activar
            # la detección de inicio de captura.
            try:
                lead = (
                    contexto
                    .get("session", {})
                    .get("lead_profile", {})
                )
                memory = lead.get("conversation_memory", {})
                memory["cta_sent"] = False
            except Exception:
                pass

            return {

                "message": (
                    "Perfecto 😊 "
                    "Voy a pedirte unos datos básicos "
                    "para poder orientarte mejor.\n\n"
                    f"{PREGUNTAS[siguiente]}"
                )
            }

        # ====================================================
        # NO ACTIVO
        # ====================================================

        if not data_state.get(
            "active"
        ):

            return {}

        # ====================================================
        # CURRENT FIELD
        # ====================================================

        current_field = data_state.get(
            "current_field"
        )

        # ====================================================
        # NOMBRE
        # ====================================================

        if current_field == "nombre":

            nombre = extraer_nombre(
                texto_usuario
            )

            if not nombre:

                return {

                    "message": (
                        "No te he entendido bien 😅 "
                        "¿Cómo te llamas?"
                    )
                }

            user_profile[
                "nombre"
            ] = nombre

        # ====================================================
        # APELLIDOS
        # ====================================================

        elif current_field == "apellidos":

            if not apellidos_validos(
                texto_usuario
            ):

                return {

                    "message": (
                        "¿Puedes decirme "
                        "tus apellidos?"
                    )
                }

            user_profile[
                "apellidos"
            ] = texto_usuario.title()

        # ====================================================
        # EMAIL
        # ====================================================

        elif current_field == "email":

            if not validar_email(
                texto_usuario
            ):

                return {

                    "message": (
                        "Ese email no parece válido 😅 "
                        "¿Puedes escribirlo otra vez?"
                    )
                }

            user_profile[
                "email"
            ] = texto_usuario

        # ====================================================
        # TELÉFONO
        # ====================================================

        elif current_field == "telefono":

            if not validar_telefono(
                texto_usuario
            ):

                return {

                    "message": (
                        "Ese teléfono no parece válido 😅 "
                        "¿Puedes escribirlo otra vez?"
                    )
                }

            user_profile[
                "telefono"
            ] = texto_usuario

        # ====================================================
        # LOCALIDAD
        # ====================================================

        elif current_field == "localidad":

            if len(texto_usuario) < 2:

                return {

                    "message": (
                        "¿Desde qué ciudad "
                        "nos escribes?"
                    )
                }

            user_profile[
                "localidad"
            ] = texto_usuario.title()

        # ====================================================
        # SIGUIENTE
        # ====================================================

        siguiente = siguiente_campo(
            user_profile
        )

        # ====================================================
        # TERMINADO
        # ====================================================

        if not siguiente:

            data_state["active"] = False

            data_state["finished"] = True

            # Restablece la bandera de cierre para que el orquestador sepa
            # enviar un mensaje de despedida la próxima vez que procese el
            # contexto.
            data_state["closing_sent"] = False

            data_state[
                "current_field"
            ] = None

            return {

                "message": (
                    "Perfecto 😊 "
                    "Ya tengo todos tus datos guardados.\n\n"
                    "En breve, uno de nuestros comerciales se pondrá en contacto contigo "
                    "para orientarte mejor. ¡Hasta luego!"
                )
            }

        # ====================================================
        # CONTINUAR
        # ====================================================

        data_state[
            "current_field"
        ] = siguiente

        return {

            "message": PREGUNTAS[
                siguiente
            ]
        }

    except Exception as e:

        print(
            "\n❌ ERROR DATA AGENT"
        )

        print(str(e))

        return {}
