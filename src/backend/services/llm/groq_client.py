# ============================================================
# GROQ CLIENT V1 - REAL WORKING CLIENT
# ============================================================

from openai import OpenAI
from dotenv import load_dotenv

import os
import re

# ============================================================
# ENV
# ============================================================

load_dotenv()

# ============================================================
# API KEY
# ============================================================

GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY"
)

# ============================================================
# CLIENT
# ============================================================

client = None


def get_client():

    global client

    if not GROQ_API_KEY:

        print(
            "\n⚠️ GROQ_API_KEY no configurada"
        )

        return None

    if client is None:

        client = OpenAI(

            api_key=GROQ_API_KEY,

            base_url="https://api.groq.com/openai/v1"
        )

    return client

# ============================================================
# CONFIG
# ============================================================

MODEL = "llama-3.3-70b-versatile"

DEFAULT_TEMPERATURE = 0.35

DEFAULT_MAX_TOKENS = 180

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
# MAIN
# ============================================================

def generar_texto(

    prompt: str,

    temperature: float = DEFAULT_TEMPERATURE,

    max_tokens: int = DEFAULT_MAX_TOKENS
):

    try:

        print(
            "\n🔥🔥🔥 USANDO GROQ REAL 🔥🔥🔥"
        )

        # ====================================================
        # REQUEST
        # ====================================================

        active_client = get_client()

        if active_client is None:

            return ""

        response = active_client.chat.completions.create(

            model=MODEL,

            messages=[

                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=temperature,

            max_tokens=max_tokens
        )

        # ====================================================
        # CONTENT
        # ====================================================

        texto = (

            response
            .choices[0]
            .message
            .content
        )

        texto = limpiar_texto(
            texto
        )

        return texto

    except Exception as e:

        print(
            "\n❌ ERROR GROQ CLIENT"
        )

        print(str(e))

        return ""
