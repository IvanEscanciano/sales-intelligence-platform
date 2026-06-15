# ============================================================
# QUALIFICATION AGENT V13 - COMMERCIAL LEAD ENGINE
# ============================================================

from typing import Dict
import re

from backend.services.agents.fp_catalog import detectar_topics_formacion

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


def contiene_keyword(
    texto: str,
    palabra: str
):
    if palabra == "ia":
        return bool(
            re.search(r"\bia\b", texto)
        )

    return palabra in texto

# ============================================================
# HIGH INTENT
# ============================================================

HIGH_INTENT = [

    "precio",
    "matricula",
    "matrícula",
    "financiacion",
    "financiación",
    "practicas",
    "prácticas",
    "trabajo",
    "empleo",
    "salario",
    "salarios",
    "sueldo",
    "cuanto cuesta",
    "merece la pena",
    "vale la pena",
    "salidas"
]

HIGH_INTENT += [
    "quiero inscribirme",
    "quiero matricularme",
    "quiero apuntarme",
    "contactar con un comercial",
    "contactar con un asesor",
    "que me llame",
]

# ============================================================
# MEDIUM INTENT
# ============================================================

MEDIUM_INTENT = [

    "backend",
    "frontend",
    "python",
    "fastapi",
    "react",
    "api",
    "bases de datos",
    "empresa",
    "empresas",
    "ia",
    "automatizacion",
    "automatización"
]

MEDIUM_INTENT += [
    "administracion y finanzas",
    "administración y finanzas",
    "finanzas",
    "contabilidad",
    "fiscalidad",
    "recursos humanos",
    "asistente bucodental",
    "higiene bucodental",
    "bucodental",
    "dental",
    "odontologia",
    "odontología",
    "higienista",
]

# ============================================================
# LOW INTENT
# ============================================================

LOW_INTENT = [

    "dam",
    "asir",
    "daw",
    "fp",
    "grado",
    "programacion",
    "programación",
    "tecnologia",
    "tecnologías"
]

LOW_INTENT += [
    "desarrollo de aplicaciones multiplataforma",
    "ciclo formativo",
    "grado superior",
    "modulo",
    "módulo",
]

# ============================================================
# COMMERCIAL TRIGGERS
# ============================================================

COMMERCIAL_TRIGGERS = [

    "quiero informacion",
    "quiero información",
    "me interesa",
    "quiero saber",
    "informacion",
    "información",
    "quiero apuntarme",
    "quiero matricularme",
    "quiero inscribirme",
    "contacto",
    "llamada"
]

# ============================================================
# DETECTAR INTENCIÓN
# ============================================================

def detectar_intencion(
    texto: str
):

    texto = normalizar(
        texto
    )

    # ========================================================
    # HIGH
    # ========================================================

    for palabra in HIGH_INTENT:

        if contiene_keyword(texto, palabra):
            return "high"

    # ========================================================
    # MEDIUM
    # ========================================================

    for palabra in MEDIUM_INTENT:

        if contiene_keyword(texto, palabra):
            return "medium"

    return "low"

# ============================================================
# DETECTAR TRIGGER
# ============================================================

def detectar_trigger_comercial(
    texto: str
):

    texto = normalizar(
        texto
    )

    for trigger in COMMERCIAL_TRIGGERS:

        if trigger in texto:
            return True

    return False

# ============================================================
# SCORE
# ============================================================

def calcular_incremento(
    texto: str
):

    texto = normalizar(
        texto
    )

    incremento = 0

    # ========================================================
    # HIGH INTENT
    # ========================================================

    for palabra in HIGH_INTENT:
        if contiene_keyword(texto, palabra):
            incremento += 20

    # ========================================================
    # MEDIUM INTENT
    # ========================================================

    for palabra in MEDIUM_INTENT:
        if contiene_keyword(texto, palabra):
            incremento += 10

    # ========================================================
    # LOW INTENT
    # ========================================================

    for palabra in LOW_INTENT:
        if contiene_keyword(texto, palabra):
            incremento += 5

    # ========================================================
    # TRIGGERS (inscripción, contacto, etc.)
    # ========================================================

    if detectar_trigger_comercial(texto):
        incremento += 20

    # ========================================================
    # MENSAJE LARGO (indicador de compromiso)
    # ========================================================

    if len(texto.split()) >= 10:
        incremento += 5

    return min(incremento, 100)

# ============================================================
# LEAD LEVEL
# ============================================================

def calcular_lead_level(
    score: int
):

    if score >= 85:
        return "hot"

    if score >= 55:
        return "warm"

    return "cold"

# ============================================================
# STAGE
# ============================================================

def calcular_stage(
    score: int
):

    if score >= 85:
        return "conversion"

    if score >= 55:
        return "qualification"

    if score >= 30:
        return "consideration"

    return "exploration"

# ============================================================
# ENGAGEMENT
# ============================================================

def calcular_engagement(
    history
):

    mensajes_usuario = [

        x for x in history

        if x.get("role") == "user"
    ]

    total = len(
        mensajes_usuario
    )

    if total >= 8:
        return "high"

    if total >= 4:
        return "medium"

    return "low"

# ============================================================
# TOPICS
# ============================================================

def detectar_topics(
    texto: str
):

    return detectar_topics_formacion(
        texto
    )

    texto = normalizar(
        texto
    )

    topics = []

    mapa = {

        "backend": [

            "backend",
            "python",
            "fastapi",
            "api"
        ],

        "frontend": [

            "frontend",
            "react",
            "javascript",
            "web"
        ],

        "empleabilidad": [

            "empleo",
            "trabajo",
            "empresa",
            "empresas",
            "practicas",
            "prácticas",
            "salidas"
        ],

        "salarios": [

            "salario",
            "salarios",
            "sueldo",
            "euros"
        ],

        "matricula": [

            "matricula",
            "matrícula",
            "precio",
            "financiacion",
            "financiación"
        ],

        "ia": [

            "ia",
            "automatizacion",
            "automatización",
            "llm",
            "langgraph"
        ]
    }

    for topic, palabras in mapa.items():

        for palabra in palabras:

            if palabra in texto:

                if topic not in topics:

                    topics.append(
                        topic
                    )

                break

    return topics

# ============================================================
# FLAGS
# ============================================================

def actualizar_flags(
    lead: Dict,
    score: int
):

    if "flags" not in lead:

        lead["flags"] = {}

    flags = lead["flags"]

    # ========================================================
    # COMMERCIAL
    # ========================================================

    flags[
        "activar_comercial"
    ] = score >= 20

    # ========================================================
    # DATA
    # ========================================================

    flags[
        "activar_datos"
    ] = score >= 85

# ============================================================
# MAIN
# ============================================================

def procesar_qualification(
    contexto: Dict
):

    try:

        texto_usuario = limpiar_texto(

            contexto.get(
                "input",
                ""
            )
        )

        session = contexto.get(
            "session",
            {}
        )

        lead = session.get(
            "lead_profile",
            {}
        )

        history = contexto.get(
            "history",
            []
        )

        # ====================================================
        # SCORE ACTUAL
        # ====================================================

        score_actual = lead.get(
            "score",
            0
        )

        # ====================================================
        # INCREMENTO
        # ====================================================

        incremento = calcular_incremento(
            texto_usuario
        )

        nuevo_score = min(
            100,
            score_actual + incremento
        )

        lead["score"] = nuevo_score

        # ====================================================
        # LEVEL
        # ====================================================

        lead_level = calcular_lead_level(
            nuevo_score
        )

        lead[
            "lead_level"
        ] = lead_level

        # ====================================================
        # STAGE
        # ====================================================

        stage = calcular_stage(
            nuevo_score
        )

        lead[
            "commercial_stage"
        ] = stage

        lead[
            "conversation_stage"
        ] = stage

        # ====================================================
        # ENGAGEMENT
        # ====================================================

        engagement = calcular_engagement(
            history
        )

        lead[
            "engagement_level"
        ] = engagement

        # ====================================================
        # INTENCIÓN
        # ====================================================

        urgency = detectar_intencion(
            texto_usuario
        )

        lead[
            "commercial_urgency"
        ] = urgency

        # ====================================================
        # TOPICS
        # ====================================================

        nuevos_topics = detectar_topics(
            texto_usuario
        )

        actuales = lead.get(
            "topics_detected",
            []
        )

        for topic in nuevos_topics:

            if topic not in actuales:

                actuales.append(
                    topic
                )

        lead[
            "topics_detected"
        ] = actuales

        # ====================================================
        # FLAGS
        # ====================================================

        actualizar_flags(
            lead,
            nuevo_score
        )

        # ====================================================
        # MEMORY
        # ====================================================

        if "conversation_memory" not in lead:

            lead[
                "conversation_memory"
            ] = {}

        lead[
            "conversation_memory"
        ][
            "last_score"
        ] = nuevo_score

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n📊 QUALIFICATION"
        )

        print({

            "score": nuevo_score,

            "lead_level": lead_level,

            "stage": stage,

            "engagement": engagement,

            "urgency": urgency,

            "topics": actuales,

            "flags": lead.get(
                "flags",
                {}
            )
        })

        return {

            "agent": "qualification",

            "score": nuevo_score,

            "lead_level": lead_level,

            "stage": stage,

            "engagement": engagement,

            "urgency": urgency,

            "topics": actuales,

            "flags": lead.get(
                "flags",
                {}
            )
        }

    except Exception as e:

        print(
            "\n❌ ERROR QUALIFICATION"
        )

        print(str(e))

        return {

            "agent": "qualification",

            "score": 0,

            "lead_level": "cold",

            "stage": "exploration",

            "engagement": "low",

            "urgency": "low",

            "topics": [],

            "flags": {}
        }
