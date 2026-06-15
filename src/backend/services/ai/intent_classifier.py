# ============================================================
# INTENT CLASSIFIER V6 - CLEAN CONVERSATIONAL DETECTION
# ============================================================

import re

from backend.services.agents.fp_catalog import detectar_topics_formacion

# ============================================================
# TOPICS
# ============================================================

TOPIC_KEYWORDS = {

    "backend": [

        "backend",
        "api",
        "apis",
        "fastapi",
        "python",
        "sql",
        "base de datos",
        "microservicios",
        "servidor"
    ],

    "frontend": [

        "frontend",
        "react",
        "html",
        "css",
        "javascript",
        "web",
        "interfaz"
    ],

    "empleabilidad": [

        "empleo",
        "trabajo",
        "empresa",
        "empresas",
        "salidas",
        "practicas",
        "prácticas",
        "contrato"
    ],

    "salarios": [

        "salario",
        "salarios",
        "sueldo",
        "sueldos",
        "euros",
        "dinero"
    ],

    "dam": [

        "dam",
        "daw",
        "asir",
        "fp",
        "grado",
        "ciclo"
    ],

    "ia": [

        "ia",
        "inteligencia artificial",
        "automatizacion",
        "automatización",
        "llm",
        "langgraph",
        "langchain",
        "rag"
    ],

    "matricula": [

        "matricula",
        "matrícula",
        "precio",
        "financiacion",
        "financiación",
        "apuntarme",
        "matricularme",
        "inscribirme"
    ]
}

# ============================================================
# SMALLTALK
# ============================================================

SMALLTALK = [

    "hola",
    "holaa",
    "buenas",
    "ok",
    # Eliminamos «vale» del listado de small talk para que pueda
    # interpretarse como una confirmación en lugar de un saludo vacío.
    "perfecto",
    "entiendo",
    "claro",
    "bien",
    "genial",
    "gracias",
    "correcto"
    ,
    # Added variations to capture common typos and composite greetings
    "holas",
    "vale gracias",
    # Additional combinations and variations for polite acknowledgements
    "vale, gracias",
    "okey",
    "okey gracias",
    "okey, gracias",
    "gracias!",
    "muchas gracias",
    "vale!",
    "vale ok"
    ,
    # Reconoce respuestas negativas cortas como parte del smalltalk. Esto evita
    # reactivar la conversación cuando el usuario simplemente responde "no" o
    # "no gracias" tras la captura de datos.
    "no",
    "no gracias",
    "no, gracias"
    ,
    # Respuestas afirmativas breves como «si» y «sí» se tratan como follow‑ups
    # (ver lista FOLLOWUPS) en lugar de small talk para que el asistente pueda
    # responder a preguntas previas de forma contextual. Por tanto, no las
    # incluimos en SMALLTALK.
]

# ============================================================
# FOLLOWUPS
# ============================================================

FOLLOWUPS = [
    
    "si",
    "sí",
    "y",
    "y?",
    "entonces",
    "como",
    "cómo",
    "porque",
    "por que",
    # Respuestas breves que indican aceptación o continuidad de la
    # conversación. Al considerarlas como follow‑ups, el asistente evita
    # clasificarlas como preguntas nuevas y puede avanzar con el contexto.
    "vale",
    "venga",
    "dale",
    "vamos",
    "va",
    "claro",
    "por supuesto"
]

# ============================================================
# NEGATIVE
# ============================================================

NEGATIVE = [

    "que coño",
    "wtf",
    "eres tonto",
    "que mierda",
    "no entiendes",
    "estas tonto",
    "idiota"
]

# ============================================================
# HELPERS
# ============================================================

def limpiar(
    texto: str
):

    if not texto:
        return ""

    texto = texto.lower()

    texto = re.sub(
        r"\s+",
        " ",
        texto
    )

    return texto.strip()

# ============================================================
# DETECTAR TOPICS
# ============================================================

def detectar_topics(
    texto: str
):

    return detectar_topics_formacion(
        texto
    )

# ============================================================
# SMALLTALK
# ============================================================

def es_smalltalk(
    texto: str
):
    """
    Determine if the text should be treated as small talk.

    This function no longer requires an exact match; if any word in the
    message matches a known small talk token, or the whole message matches,
    it is classified as small talk. This allows for phrases like
    "vale gracias" or "holas" to be captured.
    """
    if not texto:
        return False
    texto = texto.strip()
    # Token based check: detect small talk only when the message is short and all
    # tokens (after cleaning) are within the known small‑talk list. This avoids
    # misclassifying inputs like "vale, hablame de salarios" as small talk.
    tokens = [t.strip() for t in texto.split()]
    cleaned_tokens = [
        t.strip(".,!?¡¿") for t in tokens
    ]
    if cleaned_tokens and len(cleaned_tokens) <= 3:
        return all(token in SMALLTALK for token in cleaned_tokens)
    return False

# ============================================================
# FOLLOWUP
# ============================================================

def es_followup(
    texto: str
):
    """
    Return True if the message is a follow‑up. This checks individual words
    within the message instead of requiring an exact string match so that
    messages like "y entonces" are recognised.
    """
    if not texto:
        return False
    texto = texto.strip()
    if texto in FOLLOWUPS:
        return True
    tokens = [t.strip() for t in texto.split()]
    cleaned_tokens = [
        t.strip(".,!?¡¿") for t in tokens
    ]
    return any(token in FOLLOWUPS for token in cleaned_tokens)

# ============================================================
# NEGATIVO
# ============================================================

def es_negativo(
    texto: str
):

    for item in NEGATIVE:

        if item in texto:
            return True

    return False

# ============================================================
# PREGUNTA
# ============================================================

def es_pregunta(
    texto: str
):

    preguntas = [

        "que",
        "qué",
        "como",
        "cómo",
        "cuanto",
        "cuánto",
        "donde",
        "dónde",
        "merece la pena",
        "vale la pena"
    ]

    for item in preguntas:

        if item in texto:
            return True

    return False

# ============================================================
# EXPLORACIÓN
# ============================================================

def es_exploracion(
    texto: str
):

    triggers = [

        "quiero saber",
        "hablame",
        "háblame",
        "informacion",
        "información",
        "explicame",
        "explícame",
        "me interesa",
        "quiero informacion",
        "quiero información",
        "un poco de todo"
    ]

    for item in triggers:

        if item in texto:
            return True

    return False

# ============================================================
# DETECTAR INTENCIÓN PRINCIPAL
# ============================================================

def detectar_tipo(
    texto: str,
    topics
):

    if topics:

        if "matricula" in topics:
            return "commercial"

        return "technology"

    if es_pregunta(texto):
        return "question"

    if es_exploracion(texto):
        return "exploration"

    return "general"

# ============================================================
# MAIN
# ============================================================

def clasificar_intencion_ia(

    texto_usuario: str,

    contexto_previo=""
):

    try:

        texto = limpiar(
            texto_usuario
        )

        print(
            "\n🧠 INTENT CLASSIFIER"
        )

        print(
            f"➡️ TEXTO: {texto}"
        )

        # ====================================================
        # NEGATIVE
        # ====================================================

        if es_negativo(texto):

            result = {

                "tipo": "negative",

                "topic": "general",

                "topics": [],

                "exploration": False,

                "confidence": 0.95
            }

            print(result)

            return result

        # ====================================================
        # SMALLTALK
        # ====================================================

        if es_smalltalk(texto):

            result = {

                "tipo": "smalltalk",

                "topic": "general",

                "topics": [],

                "exploration": False,

                "confidence": 0.95
            }

            print(result)

            return result

        # ====================================================
        # FOLLOWUP
        # ====================================================

        if es_followup(texto):

            result = {

                "tipo": "followup",

                "topic": "general",

                "topics": [],

                "exploration": False,

                "confidence": 0.80
            }

            print(result)

            return result

        # ====================================================
        # TOPICS
        # ====================================================

        topics = detectar_topics(
            texto
        )

        # ====================================================
        # TIPO
        # ====================================================

        tipo = detectar_tipo(
            texto,
            topics
        )

        # ====================================================
        # RESULT
        # ====================================================

        result = {

            "tipo": tipo,

            "topic": (

                topics[0]
                if topics
                else "general"
            ),

            "topics": topics,

            "exploration": es_exploracion(
                texto
            ),

            "confidence": (

                0.92
                if topics
                else 0.70
            )
        }

        print(result)

        return result

    except Exception as e:

        print(
            "\n❌ ERROR INTENT CLASSIFIER"
        )

        print(str(e))

        return {

            "tipo": "general",

            "topic": "general",

            "topics": [],

            "exploration": False,

            "confidence": 0.20
        }
