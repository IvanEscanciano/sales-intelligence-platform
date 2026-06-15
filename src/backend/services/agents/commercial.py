# ============================================================
# COMMERCIAL AGENT V13 - REAL SALES CONVERSATION
# ============================================================

from typing import Dict
import re

from backend.services.agents.conversation_policy import (
    limpiar_cta_captura,
    puede_ofrecer_captura,
)
from backend.services.agents.fp_catalog import (
    COURSE_ADMIN,
    COURSE_BUCODENTAL,
    COURSE_DAM,
    COURSE_TOPICS,
    detectar_topics_formacion,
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
# DETECTORES
# ============================================================

def detectar_interes_real(
    texto: str
):

    texto = normalizar(
        texto
    )

    if detectar_topics_formacion(
        texto
    ):
        return True

    keywords = [

        "trabajo",
        "empleo",
        "empresa",
        "empresas",
        "practicas",
        "prácticas",
        "matricula",
        "matrícula",
        "precio",
        "salario",
        "sueldo",
        "backend",
        "python",
        "inteligencia artificial",
        "futuro",
        "merece la pena",
        "vale la pena",
        "salidas",
        "contrato"
    ]

    for palabra in keywords:

        if palabra in texto:
            return True

    if re.search(r"\bia\b", texto):
        return True

    return False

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
            "javascript"
        ],

        "empleabilidad": [

            "empleo",
            "trabajo",
            "empresa",
            "empresas",
            "practicas",
            "prácticas"
        ],

        "salarios": [

            "salario",
            "salarios",
            "sueldo",
            "euros"
        ],

        "ia": [

            "ia",
            "automatizacion",
            "automatización",
            "llm"
        ],

        "matricula": [

            "matricula",
            "matrícula",
            "precio",
            "financiacion",
            "financiación"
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
# MEMORY
# ============================================================

def actualizar_memoria(
    contexto: Dict,
    topics
):

    lead = (

        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

    actuales = lead.get(
        "commercial_interest",
        []
    )

    for topic in topics:

        if topic not in actuales:

            actuales.append(
                topic
            )

    lead[
        "commercial_interest"
    ] = actuales

# ============================================================
# HOOKS
# ============================================================

def hook_dam():
    return (
        "DAM encaja si te atrae crear aplicaciones, resolver problemas con codigo y construir proyectos que puedas enseñar en entrevistas."
    )


def hook_administracion_finanzas():
    return (
        "Administracion y Finanzas encaja si te interesan empresa, contabilidad, gestion y decisiones economicas con salida profesional transversal."
    )


def hook_asistente_bucodental():
    return (
        "Asistente Bucodental encaja si te gusta el trato con pacientes y quieres trabajar en un entorno sanitario practico y cercano."
    )


def hook_backend():
    """
    Mensaje breve sobre backend y automatización.

    Se condensan dos ideas en una única frase para mantener las respuestas concisas.
    """
    return (
        "Backend y automatización ofrecen muchas oportunidades; en SalesIntelligencePlatform te enseñamos con proyectos reales para que salgas preparado."
    )

def hook_ia():
    """
    Mensaje breve sobre IA y programación. Se combinan las frases para
    mantener una longitud moderada.
    """
    return (
        "La combinación de programación e IA está creciendo; nuestros programas integran IA práctica para que te diferencies."
    )

def hook_empleo():
    return (
        "Las salidas dependen del ciclo: DAM apunta a software, Administracion y Finanzas a gestion empresarial y Asistente Bucodental a clinica dental."
    )

    """
    Mensaje abreviado sobre empleabilidad. Enfatiza la demanda de perfiles técnicos
    y la preparación ofrecida por SalesIntelligencePlatform en una sola frase.
    """
    return (
        "Muchas empresas buscan perfiles técnicos capaces de programar y automatizar; en SalesIntelligencePlatform te preparamos para esas oportunidades."
    )

def hook_salarios():
    return (
        "La proyeccion salarial depende del ciclo, ciudad, experiencia y empresa; SalesIntelligencePlatform te ayuda a entender opciones sin prometer cifras cerradas."
    )

    """
    Mensaje abreviado sobre salarios y crecimiento. Se unen las ideas en una
    frase con conjunción para ganar brevedad.
    """
    return (
        "Los perfiles técnicos pueden mejorar su proyección salarial con experiencia; en SalesIntelligencePlatform trabajas habilidades prácticas para acercarte a mejores oportunidades."
    )

def hook_general():
    return (
        "En SalesIntelligencePlatform puedes comparar DAM, Administracion y Finanzas y Asistente Bucodental para elegir el ciclo que mejor encaje contigo."
    )

    """
    Mensaje abreviado sobre DAM. Destaca la versatilidad y la formación en una
    sola frase para mantener la concisión.
    """
    return (
        "Un ciclo como DAM te permite especializarte en áreas de alta demanda; nuestros módulos te preparan para dar ese salto."
    )

# ============================================================
# CTA
# ============================================================

def generar_cta(
    contexto: Dict
):

    lead = (

        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

    score = lead.get(
        "score",
        0
    )

    stage = lead.get(
        "commercial_stage",
        "exploration"
    )

    topics = lead.get(
        "topics_detected",
        []
    )

    memory = lead.get(
        "conversation_memory",
        {}
    )

    # ========================================================
    # ANTI SPAM
    # ========================================================

    # En lugar de limitar la salida a un único hook por conversación,
    # se permiten múltiples hooks cuando el usuario menciona diferentes
    # intereses. Se evita únicamente repetir el mismo hook seguido.
    last_hook = memory.get("last_hook")

    # ========================================================
    # SCORE BAJO
    # ========================================================

    # Con un score demasiado bajo (menos de 10), no insistimos en temas
    # comerciales.
    if score < 10:
        return None

    # ========================================================
    # HOOKS
    # ========================================================

    respuesta = None

    if COURSE_DAM in topics:
        respuesta = hook_dam()
        key = COURSE_DAM
    elif COURSE_ADMIN in topics:
        respuesta = hook_administracion_finanzas()
        key = COURSE_ADMIN
    elif COURSE_BUCODENTAL in topics:
        respuesta = hook_asistente_bucodental()
        key = COURSE_BUCODENTAL
    elif "empleabilidad" in topics:
        respuesta = hook_empleo()
        key = "empleabilidad"
    elif "salarios" in topics:
        respuesta = hook_salarios()
        key = "salarios"
    elif score >= 40:
        respuesta = hook_general()
        key = "general"
    else:
        key = None

    # Si se trata del mismo hook que el último enviado, no repetir
    if respuesta and last_hook == key:
        respuesta = None

    # ========================================================
    # CTA
    # ========================================================

    if not respuesta:
        return None

    if not puede_ofrecer_captura(
        contexto
    ):

        limpiar_cta_captura(
            contexto
        )

        return None

    respuesta = (
        "Con lo que hemos visto, un comercial puede ampliar la información de los ciclos que te interesan "
        "y resolver tus dudas con más detalle. ¿Quieres que te pida unos datos para que el comercial te contacte?"
    )
    # Guardar el tipo de hook enviado para evitar repetir exactamente el mismo
    memory["last_hook"] = key

    return respuesta

# ============================================================
# FLAGS
# ============================================================

def activar_comercial(
    contexto: Dict
):

    lead = (

        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

    flags = lead.get(
        "flags",
        {}
    )

    flags[
        "activar_comercial"
    ] = True

    lead["flags"] = flags

# ============================================================
# MAIN
# ============================================================

def procesar_comercial(
    contexto: Dict
):

    try:

        texto_usuario = limpiar_texto(

            contexto.get(
                "input",
                ""
            )
        )

        lead = (

            contexto
            .get("session", {})
            .get("lead_profile", {})
        )

        # ====================================================
        # TOPICS
        # ====================================================

        topics = detectar_topics(
            texto_usuario
        )

        actualizar_memoria(
            contexto,
            topics
        )

        # ====================================================
        # INTERÉS
        # ====================================================

        interes_real = detectar_interes_real(
            texto_usuario
        )

        # ====================================================
        # SCORE
        # ====================================================

        score = lead.get(
            "score",
            0
        )

        # ====================================================
        # STAGE
        # ====================================================

        stage = calcular_stage(
            score
        )

        lead[
            "commercial_stage"
        ] = stage

        # ====================================================
        # ACTIVAR COMERCIAL
        # ====================================================

        if interes_real or score >= 20:

            activar_comercial(
                contexto
            )

        # ====================================================
        # CTA
        # ====================================================

        memory = lead.get(
            "conversation_memory",
            {}
        )

        curso_nuevo = next(
            (
                topic
                for topic in topics
                if topic in COURSE_TOPICS
            ),
            None
        )

        curso_activo = memory.get(
            "active_course"
        )

        turno_actual = memory.get(
            "turn_count",
            0
        )

        if curso_activo and curso_nuevo and curso_nuevo != curso_activo:
            memory["course_switch_block_until_turn"] = max(
                memory.get("course_switch_block_until_turn", 0),
                turno_actual + 2
            )
            memory["last_data_reoffer_turn"] = max(
                memory.get("last_data_reoffer_turn", 0),
                turno_actual
            )
            hook = None
        else:
            hook = generar_cta(
                contexto
            )

        # Actualizar la bandera CTA en la memoria. Si se envía un hook con CTA,
        # cta_sent se mantiene en True (set por generar_cta). Si no se envía
        # hook, restablecemos la bandera a False para evitar que una aceptación
        # posterior active inadvertidamente la captura de datos.
        if not hook:
            memory["cta_sent"] = False

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n💼 COMMERCIAL"
        )

        print({

            "topics": topics,

            "score": score,

            "stage": stage,

            "real_interest": interes_real,

            "hook": hook
        })

        return {

            "agent": "commercial",

            "topics": topics,

            "score": score,

            "stage": stage,

            "real_interest": interes_real,

            "hook": hook
        }

    except Exception as e:

        print(
            "\n❌ ERROR COMMERCIAL"
        )

        print(str(e))

        return {

            "agent": "commercial",

            "topics": [],

            "score": 0,

            "stage": "exploration",

            "real_interest": False,

            "hook": None
        }
