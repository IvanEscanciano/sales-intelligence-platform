# ============================================================
# OLLAMA CLIENT V12 - STABLE GENERATION CLIENT
# ============================================================

import requests
import json
import re

# ============================================================
# CONFIG
# ============================================================

OLLAMA_URL = "http://localhost:11434/api/generate"

MODEL = "llama3:8b"

DEFAULT_TEMPERATURE = 0.55

DEFAULT_TOP_P = 0.88

DEFAULT_REPEAT_PENALTY = 1.18

DEFAULT_MAX_TOKENS = 120

TIMEOUT = 120

# ============================================================
# HELPERS
# ============================================================

def limpiar_texto(
    texto: str
) -> str:

    if not texto:
        return ""

    texto = texto.strip()

    texto = re.sub(
        r"\s+",
        " ",
        texto
    )

    texto = re.sub(
        r"\n{3,}",
        "\n\n",
        texto
    )

    return texto

# ============================================================
# CLEAN RESPONSE
# ============================================================

def limpiar_respuesta(
    respuesta: str
) -> str:

    if not respuesta:
        return ""

    respuesta = limpiar_texto(
        respuesta
    )

    basura = [

        "Como modelo de IA",
        "Como asistente IA",
        "Como inteligencia artificial",
        "Estoy aquí para ayudarte",
        "¿Te gustaría saber más?",
        "Claro, aquí tienes",
        "Como experto",
        "Entiendo tu frustración"
    ]

    for b in basura:

        respuesta = respuesta.replace(
            b,
            ""
        )

    respuesta = limpiar_texto(
        respuesta
    )

    # ========================================================
    # CORTAR REPETICIÓN
    # ========================================================

    frases = respuesta.split(".")

    finales = []

    usadas = set()

    for frase in frases:

        limpia = limpiar_texto(
            frase
        )

        if not limpia:
            continue

        reducida = limpia.lower()

        if reducida in usadas:
            continue

        usadas.add(
            reducida
        )

        finales.append(
            limpia
        )

    respuesta = ". ".join(
        finales
    )

    respuesta = limpiar_texto(
        respuesta
    )

    # ========================================================
    # LIMITAR
    # ========================================================

    if len(respuesta) > 450:

        respuesta = respuesta[:450]

    # ========================================================
    # CIERRE LIMPIO
    # ========================================================

    ultima = max(

        respuesta.rfind("."),

        respuesta.rfind("!"),

        respuesta.rfind("?")
    )

    if ultima > 40:

        respuesta = respuesta[:ultima + 1]

    return respuesta.strip()

# ============================================================
# FALLBACK
# ============================================================

def construir_fallback():

    return (
        "Ahora mismo DAM sigue teniendo "
        "bastante salida relacionada con "
        "backend, desarrollo web y automatización."
    )

# ============================================================
# REQUEST
# ============================================================

def generar_texto(

    prompt: str,

    temperature: float = DEFAULT_TEMPERATURE,

    max_tokens: int = DEFAULT_MAX_TOKENS
):

    try:

        payload = {

            "model": MODEL,

            "prompt": prompt,

            "stream": False,

            "options": {

                "temperature": temperature,

                "top_p": DEFAULT_TOP_P,

                "repeat_penalty": (

                    DEFAULT_REPEAT_PENALTY
                ),

                "num_predict": max_tokens
            }
        }

        response = requests.post(

            OLLAMA_URL,

            json=payload,

            timeout=TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        texto = data.get(
            "response",
            ""
        )

        texto = limpiar_respuesta(
            texto
        )

        if not texto:

            return construir_fallback()

        return texto

    except Exception as e:

        print(
            "\n❌ ERROR OLLAMA CLIENT"
        )

        print(str(e))

        return construir_fallback()