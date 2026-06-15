# ============================================================
# OUTPUT PROCESSING V5 - CENTRAL RESPONSE PIPELINE
# ============================================================

from typing import Dict
from datetime import datetime
import re

# ============================================================
# LIMPIEZA TEXTO
# ============================================================

def limpiar_texto(
    texto: str
):

    if not texto:
        return ""

    texto = texto.strip()

    texto = re.sub(
        r"\n{3,}",
        "\n\n",
        texto
    )

    texto = re.sub(
        r"[ ]{2,}",
        " ",
        texto
    )

    return texto.strip()

# ============================================================
# CAPITALIZACIÓN
# ============================================================

def capitalizar_inicio(
    texto: str
):

    if not texto:
        return ""

    texto = texto.strip()

    return texto[0].upper() + texto[1:]

# ============================================================
# NORMALIZAR ENUMERACIONES
# ============================================================

def normalizar_enumeraciones(
    texto: str
):

    reemplazos = [

        ("- ", "• "),
        ("•  ", "• "),
        ("\n•", "\n• "),
        ("• •", "•")
    ]

    for viejo, nuevo in reemplazos:

        texto = texto.replace(
            viejo,
            nuevo
        )

    return texto

# ============================================================
# FORMATO CONVERSACIONAL
# ============================================================

def unificar_parrafo(
    texto: str
):

    texto = texto.replace(
        "\r\n",
        "\n"
    )

    bloques = re.split(
        r"\n\s*\n",
        texto.strip()
    )

    if len(bloques) <= 1:

        texto = re.sub(
            r"\s*\n+\s*",
            " ",
            texto
        )

        return limpiar_texto(
            texto
        )

    bloques_limpios = []

    for bloque in bloques:

        bloque = re.sub(
            r"\s*\n+\s*",
            " ",
            bloque
        )

        bloque = limpiar_texto(
            bloque
        )

        if bloque:

            bloques_limpios.append(
                bloque
            )

    return "\n\n".join(
        bloques_limpios
    )


def limitar_a_una_pregunta(
    texto: str
):

    if texto.count("?") <= 1:
        return texto

    if "\n\n" in texto:

        bloques = texto.split(
            "\n\n"
        )

        bloques_limpios = []

        for index, bloque in enumerate(
            bloques
        ):

            if index < len(bloques) - 1:

                bloque = re.sub(
                    r"[^.!?]*\?",
                    "",
                    bloque
                )

            elif bloque.count("?") > 1:

                cierre = bloque.find("?")

                bloque = bloque[:cierre + 1]

            bloque = limpiar_texto(
                bloque
            )

            if bloque:

                bloques_limpios.append(
                    bloque
                )

        return "\n\n".join(
            bloques_limpios
        )

    cierre = texto.find("?")

    return texto[:cierre + 1]

# ============================================================
# ANTI DUPLICADOS
# ============================================================

def eliminar_duplicados(
    texto: str
):

    bloques = re.split(
        r"\n\s*\n",
        texto
    )

    finales = []

    usados = set()

    for bloque in bloques:

        limpio = bloque.strip()

        reducido = limpio.lower()

        if not limpio:
            continue

        if reducido in usados:
            continue

        usados.add(
            reducido
        )

        finales.append(
            limpio
        )

    return "\n\n".join(
        finales
    )

# ============================================================
# ANTI SALUDO REPETIDO
# ============================================================

def evitar_saludo_repetido(
    contexto: Dict,
    response: str
):

    history = contexto.get(
        "history",
        []
    )

    if len(history) < 2:
        return response

    anteriores = [

        x.get(
            "content",
            ""
        ).lower()

        for x in history[-6:]

        if x.get("role") == "assistant"
    ]

    saludos = [

        "hola 😊",
        "hola!",
        "¡hola!",
        "buenas 😊"
    ]

    response_lower = response.lower()

    if any(

        saludo in response_lower

        for saludo in saludos

    ):

        contador = 0

        for anterior in anteriores:

            if any(

                saludo in anterior

                for saludo in saludos
            ):

                contador += 1

        if contador >= 1:

            response = response.replace(
                "¡Hola! 😊",
                ""
            )

            response = response.replace(
                "Hola 😊",
                ""
            )

            response = response.strip()

    return response

# ============================================================
# LIMITADOR
# ============================================================

def limitar_response(
    texto: str
):

    # Recorta la respuesta si supera el máximo permitido. Limitamos a 650
    # caracteres para mantener la conversación ágil. Este recorte se aplica
    # después de que el generador de respuesta ya haya aplicado su propio
    # límite, por lo que actúa como protección adicional.
    if len(texto) <= 650:
        return texto

    texto = texto[:650]

    ultimo = max(

        texto.rfind("."),

        texto.rfind("!"),

        texto.rfind("?")
    )

    if ultimo > 100:

        texto = texto[:ultimo + 1]

    return texto

# ============================================================
# NORMALIZAR RESPONSE
# ============================================================

def normalizar_response(
    contexto: Dict,
    response: str
):

    if not response:

        return (
            "¿Sobre qué te gustaría "
            "informarte? 😊"
        )

    # ========================================================
    # LIMPIEZA
    # ========================================================

    response = limpiar_texto(
        response
    )

    response = unificar_parrafo(
        response
    )

    response = limitar_a_una_pregunta(
        response
    )

    # ========================================================
    # ENUMERACIONES
    # ========================================================

    response = normalizar_enumeraciones(
        response
    )

    # ========================================================
    # DUPLICADOS
    # ========================================================

    response = eliminar_duplicados(
        response
    )

    # ========================================================
    # SALUDOS
    # ========================================================

    response = evitar_saludo_repetido(

        contexto,
        response
    )

    # ========================================================
    # CAPITALIZAR
    # ========================================================

    response = capitalizar_inicio(
        response
    )

    # ========================================================
    # LIMITAR
    # ========================================================

    response = limitar_response(
        response
    )

    return response.strip()

# ============================================================
# EXTRAER USER PROFILE
# ============================================================

def extraer_user_profile(
    contexto: Dict
):

    return (

        contexto
        .get("session", {})
        .get("user_profile", {})
    )

# ============================================================
# EXTRAER LEAD PROFILE
# ============================================================

def extraer_lead_profile(
    contexto: Dict
):

    return (

        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

# ============================================================
# EXTRAER DATA STATE
# ============================================================

def extraer_data_state(
    contexto: Dict
):

    return contexto.get(
        "data_state",
        {}
    )

# ============================================================
# EXTRAER HISTORY
# ============================================================

def extraer_history(
    contexto: Dict
):

    history = contexto.get(
        "history",
        []
    )

    if len(history) > 15:

        history = history[-15:]

    return history

# ============================================================
# METADATA
# ============================================================

def construir_metadata():

    return {

        "timestamp": (

            datetime.utcnow()
            .isoformat()
        ),

        "version": (

            "v5_output_processing"
        ),

        "architecture": (

            "multiagent_llm"
        ),

        "source": (

            "output_processing"
        )
    }

# ============================================================
# OUTPUT FINAL
# ============================================================

def construir_output(
    contexto: Dict
):

    # ========================================================
    # RESPONSE
    # ========================================================

    response = normalizar_response(

        contexto,

        contexto.get(
            "response",
            ""
        )
    )

    # ========================================================
    # USER
    # ========================================================

    user_profile = extraer_user_profile(
        contexto
    )

    # ========================================================
    # LEAD
    # ========================================================

    lead_profile = extraer_lead_profile(
        contexto
    )

    # ========================================================
    # DATA
    # ========================================================

    data_state = extraer_data_state(
        contexto
    )

    # ========================================================
    # HISTORY
    # ========================================================

    history = extraer_history(
        contexto
    )

    # ========================================================
    # OUTPUT
    # ========================================================

    return {

        "success": True,

        # ====================================================
        # RESPONSE
        # ====================================================

        "response": response,

        # ====================================================
        # IDS
        # ====================================================

        "session_id": contexto.get(
            "session_id"
        ),

        "conversation_id": contexto.get(
            "conversation_id"
        ),

        # ====================================================
        # MODE
        # ====================================================

        "mode": contexto.get(
            "mode",
            "conversation"
        ),

        "close_chat": contexto.get(
            "close_chat",
            False
        ),

        # ====================================================
        # ACTIVE AGENTS
        # ====================================================

        "active_agents": contexto.get(
            "active_agents",
            []
        ),

        # ====================================================
        # USER PROFILE
        # ====================================================

        "user_profile": {

            "nombre": (
                user_profile.get(
                    "nombre"
                )
            ),

            "apellidos": (
                user_profile.get(
                    "apellidos"
                )
            ),

            "email": (
                user_profile.get(
                    "email"
                )
            ),

            "telefono": (
                user_profile.get(
                    "telefono"
                )
            ),

            "localidad": (
                user_profile.get(
                    "localidad"
                )
            )
        },

        # ====================================================
        # LEAD PROFILE
        # ====================================================

        "lead_profile": {

            "score": (
                lead_profile.get(
                    "score",
                    0
                )
            ),

            "lead_level": (
                lead_profile.get(
                    "lead_level",
                    "cold"
                )
            ),

            "conversation_stage": (

                lead_profile.get(
                    "conversation_stage",
                    "exploration"
                )
            ),

            "topics_detected": (

                lead_profile.get(
                    "topics_detected",
                    []
                )
            ),

            "engagement_level": (

                lead_profile.get(
                    "engagement_level",
                    "low"
                )
            ),

            "commercial_urgency": (

                lead_profile.get(
                    "commercial_urgency",
                    "low"
                )
            ),

            "commercial_interest": (

                lead_profile.get(
                    "commercial_interest",
                    []
                )
            ),

            "inferred_needs": (

                lead_profile
                .get(
                    "conversation_memory",
                    {}
                )
                .get(
                    "inferred_needs",
                    []
                )
            ),

            "flags": (

                lead_profile.get(
                    "flags",
                    {}
                )
            )
        },

        # ====================================================
        # DATA STATE
        # ====================================================

        "data_state": {

            "active": (
                data_state.get(
                    "active",
                    False
                )
            ),

            "finished": (
                data_state.get(
                    "finished",
                    False
                )
            ),

            "current_field": (
                data_state.get(
                    "current_field"
                )
            ),

            "imported": (
                data_state.get(
                    "imported",
                    False
                )
            ),

            "closing_sent": (
                data_state.get(
                    "closing_sent",
                    False
                )
            )
        },

        # ====================================================
        # HISTORY
        # ====================================================

        "history": history,

        # ====================================================
        # METADATA
        # ====================================================

        "metadata": construir_metadata()
    }
