# ============================================================
# ORCHESTRATOR V17 - COMMERCIAL MULTIAGENT CORE
# ============================================================

from typing import Dict
from datetime import datetime
from pathlib import Path
import json
import re

# ============================================================
# AGENTS
# ============================================================

from backend.services.ai.intent_classifier import (
    clasificar_intencion_ia
)

from backend.services.agents.qualification import (
    procesar_qualification
)

from backend.services.agents.commercial import (
    procesar_comercial
)

from backend.services.agents.data import (
    procesar_datos
)

from backend.services.agents.informative import (
    procesar_informativo
)

from backend.services.agents.conversation_policy import (
    aplazar_reoferta_datos,
    cancelar_captura_activa,
    debe_iniciar_captura,
    es_aplazamiento_datos,
    es_afirmacion as policy_es_afirmacion,
    hay_cta_captura_pendiente,
    limpiar_cta_captura,
    marcar_cta_captura,
    puede_ofrecer_captura,
    quiere_mas_informacion,
    registrar_turno_usuario,
)

from backend.services.agents.fp_catalog import (
    COURSE_TOPICS,
)

# ============================================================
# RESPONSE GENERATOR
# ============================================================

from backend.services.ai.response_generator import (
    generar_respuesta_final
)

# ============================================================
# DASHBOARD IMPORT
# ============================================================

from backend.services.session_import_service import (
    import_session_payload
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


def quitar_pregunta_final(
    texto: str
):

    partes = re.split(
        r"(?<=[.!?])\s+",
        limpiar_texto(texto)
    )

    if partes and "?" in partes[-1]:
        partes = partes[:-1]

    return limpiar_texto(
        " ".join(partes)
    )


def compactar_cta(
    texto: str
):

    return limpiar_texto(
        re.sub(
            r"\s*\n+\s*",
            " ",
            texto
        )
    )


def limpiar_pre_cta_comercial(
    texto: str
):

    if not texto:
        return ""

    partes = re.split(
        r"(?<=[.!?])\s+",
        ajustar_vocabulario_comercial(
            limpiar_texto(texto)
        )
    )

    frases_limpias = []

    for parte in partes:
        normal = normalizar(
            parte
        )

        es_cta_repetida = (
            (
                "comercial" in normal
                or "equipo" in normal
            )
            and any(
                patron in normal
                for patron in [
                    "puede proporcionarte",
                    "puede darte",
                    "puede ampliarte",
                    "puede ampliar",
                    "resolver tus dudas",
                    "te puedo conectar",
                    "puedo conectarte",
                    "ponerte en contacto",
                    "ponga en contacto",
                    "te contacte",
                    "contactarte",
                    "revisar tu caso",
                ]
            )
        )

        if es_cta_repetida:
            continue

        frases_limpias.append(
            parte
        )

    return limpiar_texto(
        " ".join(frases_limpias)
    )


def unir_respuesta_cta(
    respuesta_base: str,
    cta: str
):

    respuesta_base = limpiar_pre_cta_comercial(
        respuesta_base
    )

    if not respuesta_base:
        return cta

    return f"{respuesta_base}\n\n{cta}"


def ajustar_vocabulario_comercial(
    texto: str
):

    if not texto:
        return texto

    reemplazos = [
        (r"\buno de nuestros asesores\b", "uno de nuestros comerciales"),
        (r"\bnuestro asesor\b", "nuestro comercial"),
        (r"\bnuestros asesores\b", "nuestros comerciales"),
        (r"\bun asesor\b", "un comercial"),
        (r"\basesores\b", "comerciales"),
        (r"\basesor\b", "comercial"),
    ]

    resultado = texto

    for patron, reemplazo in reemplazos:
        resultado = re.sub(
            patron,
            reemplazo,
            resultado,
            flags=re.IGNORECASE,
        )

    return resultado


def es_cambio_informativo_durante_captura(
    texto: str
):

    texto = normalizar(
        texto
    )

    return any(
        patron in texto
        for patron in [
            "quiero saber",
            "saber mas",
            "cuentame",
            "dime mas",
            "hablame",
            "explicame",
            "salidas laborales",
            "practicas",
            "salarios",
            "salario",
            "backend",
            "frontend",
            "administracion",
            "administracion y finanzas",
            "finanzas",
            "bucodental",
            "dental",
            "higienista",
            "asistente bucodental",
            "inteligencia artificial",
        ]
    )


# ============================================================
# SALUDOS
# ============================================================

SALUDOS = [

    "hola",
    "holaa",
    "buenas",
    "hey",
    "hello",
    "hi"
]

DESPEDIDAS = [

    "adios",
    "adiós",
    "bye",
    "hasta luego",
    "nos vemos"
]

AFIRMACIONES = [

    "si",
    "sí",
    "si por favor",
    "sí por favor",
    "vale",
    "ok",
    "claro",
    "dale",
    "venga",
    "por supuesto"
]

NEGACIONES = [

    "no",
    "no gracias",
    "no, gracias",
    "mejor no"
]

# ============================================================
# SALUDO INICIAL
# ============================================================

def construir_saludo():
    return (
        "¡Hola! Me alegra hablar contigo 😊 "
        "En SalesIntelligencePlatform puedo orientarte sobre DAM, Administración y Finanzas "
        "y Asistente Bucodental. ¿Cuál te gustaría conocer?"
    )

    return (
        "¡Hola! Me alegra verte por aquí 😊 "
        "Puedo orientarte sobre DAM, programación, backend, frontend, "
        "empleabilidad, salarios, prácticas e IA. "
        "¿Sobre qué tema quieres hablar?"
    )


# ============================================================
# HISTORY
# ============================================================

def actualizar_historial(

    contexto: Dict,

    role: str,

    content: str
):

    if not content:
        return

    history = contexto.get(
        "history",
        []
    )

    history.append({

        "role": role,

        "content": content,

        "timestamp": (
            datetime.utcnow()
            .isoformat()
        )
    })

    # ========================================================
    # LIMITAR MEMORIA
    # ========================================================

    if len(history) > 25:

        history = history[-25:]

    contexto["history"] = history


# ============================================================
# SESSION
# ============================================================

def inicializar_contexto(
    contexto: Dict
):

    # ========================================================
    # SESSION
    # ========================================================

    if "session" not in contexto:

        contexto["session"] = {}

    session = contexto["session"]

    # ========================================================
    # USER PROFILE
    # ========================================================

    if "user_profile" not in session:

        session["user_profile"] = {

            "nombre": None,

            "apellidos": None,

            "email": None,

            "telefono": None,

            "localidad": None
        }

    # ========================================================
    # LEAD PROFILE
    # ========================================================

    if "lead_profile" not in session:

        session["lead_profile"] = {}

    lead = session["lead_profile"]

    defaults = {

        "score": 0,

        "lead_level": "cold",

        "topics_detected": [],

        "commercial_stage": "exploration",

        "commercial_interest": [],

        "engagement_level": "low",

        "commercial_urgency": "low",

        "conversation_memory": {

            "greeting_sent": False,

            "commercial_hook_sent": False,

            "last_topic": None,

            "last_user_message": None,

            "last_response": None
        }
    }

    for key, value in defaults.items():

        if key not in lead:

            lead[key] = value

    # ========================================================
    # FLAGS
    # ========================================================

    if "flags" not in lead:

        lead["flags"] = {

            "activar_comercial": False,

            "activar_datos": False
        }

    # ========================================================
    # DATA STATE
    # ========================================================

    if "data_state" not in contexto:

        contexto["data_state"] = {

            "active": False,

            "finished": False,

            "current_field": None,

            "imported": False,

            "json_saved": False,

            # Indica si ya se ha enviado el mensaje de cierre tras registrar los datos
            "closing_sent": False
        }

    else:

        # Asegura que las claves opcionales existan por defecto
        if "json_saved" not in contexto["data_state"]:

            contexto["data_state"]["json_saved"] = False

        if "closing_sent" not in contexto["data_state"]:

            contexto["data_state"]["closing_sent"] = False

    # ========================================================
    # ACTIVE AGENTS
    # ========================================================

    if "active_agents" not in contexto:

        contexto["active_agents"] = []

    # ========================================================
    # RESPONSE
    # ========================================================

    if "response" not in contexto:

        contexto["response"] = ""

    # ========================================================
    # HISTORY
    # ========================================================

    if "history" not in contexto:

        contexto["history"] = []


# ============================================================
# DETECTORES
# ============================================================

def es_saludo(
    texto: str
):

    return texto in SALUDOS


def es_despedida(
    texto: str
):

    for palabra in DESPEDIDAS:

        if palabra in texto:
            return True

    return False


def es_afirmacion(
    texto: str
):

    texto = normalizar(
        texto
    )

    return texto in AFIRMACIONES


def es_negacion(
    texto: str
):

    texto = normalizar(
        texto
    )

    return texto in NEGACIONES


def obtener_memoria(
    contexto: Dict
):

    return (

        contexto
        .get("session", {})
        .get("lead_profile", {})
        .get("conversation_memory", {})
    )


def hay_cta_inscripcion_pendiente(
    contexto: Dict
):

    memory = obtener_memoria(
        contexto
    )

    last_response = normalizar(
        memory.get("last_response", "")
    )

    if memory.get("cta_type") == "data_capture":
        return True

    return any(
        texto in last_response
        for texto in [
            "inscribirte",
            "matricularte",
            "te pida unos datos",
            "pedirte unos datos",
            "ponerte en contacto",
            "ponga en contacto",
            "asesor",
            "contacto contigo",
            "contactarte",
            "te contacte"
        ]
    )


def marcar_cta_desde_respuesta(
    contexto: Dict,
    respuesta: str
):

    memory = obtener_memoria(
        contexto
    )

    respuesta_normalizada = normalizar(
        respuesta
    )

    if any(
        texto in respuesta_normalizada
        for texto in [
            "inscribirte",
            "matricularte",
            "te pida unos datos",
            "pedirte unos datos",
            "ponerte en contacto",
            "ponga en contacto",
            "asesor",
            "contacto contigo",
            "contactarte",
            "te contacte"
        ]
    ):

        if puede_ofrecer_captura(
            contexto
        ):

            marcar_cta_captura(
                contexto
            )

        else:

            memory["cta_sent"] = False

            memory["cta_type"] = "informational_followup"

    elif "?" in respuesta and not hay_cta_captura_pendiente(contexto):

        memory["cta_sent"] = False

        memory["cta_type"] = "informational_followup"


# ============================================================
# PAYLOAD DASHBOARD / JSON
# ============================================================

def construir_payload_dashboard(
    contexto: Dict
):

    session = contexto.get(
        "session",
        {}
    )

    user = session.get(
        "user_profile",
        {}
    )

    lead = session.get(
        "lead_profile",
        {}
    )

    data_state = contexto.get(
        "data_state",
        {}
    )

    now = (
        datetime.utcnow()
        .isoformat()
    )

    session_id = contexto.get(
        "session_id"
    )

    conversation_id = contexto.get(
        "conversation_id"
    )

    lead_type = (

        "identified"
        if user.get("email")
        else "anonymous"
    )

    lead_status = lead.get(
        "lead_level",
        "cold"
    )

    interests = lead.get(
        "topics_detected",
        []
    )

    commercial_interest = lead.get(
        "commercial_interest",
        []
    )

    conversation = contexto.get(
        "history",
        []
    )

    memory = lead.get(
        "conversation_memory",
        {}
    )

    inferred_needs = memory.get(
        "inferred_needs",
        []
    )

    course_subtopics = memory.get(
        "course_subtopics",
        {}
    )

    interested_courses = list(
        memory.get(
            "interested_courses",
            []
        )
    )

    for course in COURSE_TOPICS:
        if (
            course in interests
            or course in course_subtopics
        ) and course not in interested_courses:
            interested_courses.append(
                course
            )

    interest_by_course = {
        "interested_courses": interested_courses,
        "course_subtopics": course_subtopics
    }

    return {

        "session": {

            # =================================================
            # IDS PRINCIPALES
            # =================================================

            "session_id": session_id,

            "conversation_id": conversation_id,

            "lead_type": lead_type,

            # =================================================
            # LEAD DATA - TABLA lead
            # =================================================

            "lead_data": {

                "id": session_id,

                "name": user.get(
                    "nombre"
                ),

                "surname": user.get(
                    "apellidos"
                ),

                "email": user.get(
                    "email"
                ),

                "phone": user.get(
                    "telefono"
                ),

                "city": user.get(
                    "localidad"
                ),

                "status": lead_status,

                "assigned_to": None,

                "source": "chatbot_dq_connect",

                "created_at": now,

                "updated_at": now,

                # Compatibilidad con claves españolas

                "nombre": user.get(
                    "nombre"
                ),

                "apellidos": user.get(
                    "apellidos"
                ),

                "telefono": user.get(
                    "telefono"
                ),

                "localidad": user.get(
                    "localidad"
                )
            },

            # =================================================
            # LEAD SCORING
            # =================================================

            "lead_scoring": {

                "score": lead.get(
                    "score",
                    0
                ),

                "interest_level": lead.get(
                    "lead_level",
                    "cold"
                ),

                "intention": lead.get(
                    "commercial_stage",
                    "exploration"
                ),

                "urgency": lead.get(
                    "commercial_urgency",
                    "low"
                ),

                "engagement_level": lead.get(
                    "engagement_level",
                    "low"
                ),

                "conversation_stage": lead.get(
                    "conversation_stage",
                    lead.get(
                        "commercial_stage",
                        "exploration"
                    )
                )
            },

            # =================================================
            # INTERESES
            # =================================================

            "interests": interests,

            "commercial_interest": commercial_interest,

            "interest_by_course": interest_by_course,

            # =================================================
            # CONVERSATION - TABLAS conversation/message
            # =================================================

            "conversation_data": {

                "id": conversation_id,

                "lead_id": session_id,

                "channel": "chatbot",

                "status": (

                    "closed"
                    if data_state.get("finished")
                    else "active"
                ),

                "priority": (

                    "high"
                    if lead.get("score", 0) >= 85
                    else "normal"
                ),

                "assigned_to": None,

                "created_at": now,

                "updated_at": now
            },

            "conversation": conversation,

            # =================================================
            # SESSION DATA - TABLA session
            # =================================================

            "session_data": {

                "id": session_id,

                "lead_id": session_id,

                "conversation_id": conversation_id,

                "is_active": not data_state.get(
                    "finished",
                    False
                ),

                "started_at": (

                    conversation[0].get("timestamp")
                    if conversation
                    else now
                ),

                "last_activity": now,

                "ended_at": (

                    now
                    if data_state.get("finished")
                    else None
                )
            },

            # =================================================
            # FOLLOW UP - TABLA follow_up
            # =================================================

            "follow_up": {

                "required": bool(
                    user.get("email")
                    or user.get("telefono")
                ),

                "lead_id": session_id,

                "assigned_to": None,

                "type": "commercial_contact",

                "title": "Seguimiento comercial chatbot",

                "description": (
                    "Lead captado desde el chatbot SIP Bot. "
                    "Revisar intereses, conversación y nivel de urgencia."
                ),

                "scheduled_at": None,

                "completed_at": None,

                "status": "pending",

                "priority": (

                    "high"
                    if lead.get("score", 0) >= 85
                    else "normal"
                ),

                "created_at": now
            },

            # =================================================
            # INTERACTION - TABLA lead_interaction
            # =================================================

            "lead_interaction": {

                "event_type": "chatbot_conversation",

                "description": (
                    "Conversación mantenida con el asistente comercial "
                    "SIP Bot."
                ),

                "metadata": {

                    "messages_count": len(
                        conversation
                    ),

                    "topics_detected": interests,

                    "commercial_interest": commercial_interest,

                    "inferred_needs": inferred_needs,

                    "interest_by_course": interest_by_course,

                    "data_state": data_state,

                    "active_agents": contexto.get(
                        "active_agents",
                        []
                    )
                }
            },

            # =================================================
            # RAW METADATA
            # =================================================

            "metadata": {

                "source": "orchestrator_v17",

                "project": "sales_intelligence_platform",

                "chatbot": "SIP Bot",

                "architecture": "multiagent_llm",

                "created_at": now,

                "data_state": data_state,

                "inferred_needs": inferred_needs,

                "interest_by_course": interest_by_course,

                "active_agents": contexto.get(
                    "active_agents",
                    []
                )
            }
        }
    }


# ============================================================
# GUARDAR JSON SESIÓN
# ============================================================

def guardar_json_sesion(
    contexto: Dict
):

    try:

        # ====================================================
        # RUTA DEL JSON
        # ====================================================

        json_path = (
            Path(__file__).resolve().parent
            / "db_simulada.json"
        )

        # ====================================================
        # PAYLOAD ACTUAL
        # ====================================================

        payload = construir_payload_dashboard(
            contexto
        )

        # ====================================================
        # LEER JSON EXISTENTE
        # ====================================================

        if json_path.exists():

            try:

                with open(
                    json_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    contenido = json.load(
                        file
                    )

                if isinstance(
                    contenido,
                    list
                ):

                    sesiones = contenido

                elif isinstance(
                    contenido,
                    dict
                ):

                    sesiones = [
                        contenido
                    ]

                else:

                    sesiones = []

            except Exception:

                sesiones = []

        else:

            sesiones = []

        # ====================================================
        # EVITAR DUPLICADOS POR SESSION_ID
        # ====================================================

        session_id_actual = (
            payload
            .get("session", {})
            .get("session_id")
        )

        sesiones_filtradas = []

        for item in sesiones:

            session_id_item = (
                item
                .get("session", {})
                .get("session_id")
            )

            if session_id_item != session_id_actual:

                sesiones_filtradas.append(
                    item
                )

        sesiones_filtradas.append(
            payload
        )

        # ====================================================
        # GUARDAR JSON
        # ====================================================

        with open(
            json_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                sesiones_filtradas,
                file,
                ensure_ascii=False,
                indent=4
            )

        contexto["data_state"][
            "json_saved"
        ] = True

        print(
            "\n✅ JSON DE SESIÓN GUARDADO"
        )

        print(
            json_path
        )

        return True

    except Exception as e:

        print(
            "\n❌ ERROR GUARDANDO JSON DE SESIÓN"
        )

        print(str(e))

        return False


# ============================================================
# IMPORT DASHBOARD
# ============================================================

def importar_dashboard(
    contexto: Dict
):

    try:

        payload = construir_payload_dashboard(
            contexto
        )

        import_session_payload(
            payload,
            source="orchestrator_v17"
        )

        contexto["data_state"][
            "imported"
        ] = True

        print(
            "\n✅ LEAD IMPORTADO"
        )

    except Exception as e:

        print(
            "\n❌ ERROR IMPORT"
        )

        print(str(e))


def conversacion_util_para_dashboard(
    contexto: Dict
):

    history = contexto.get(
        "history",
        []
    )

    mensajes_usuario = [
        item
        for item in history
        if item.get("role") == "user"
    ]

    mensajes_con_contenido = [
        item
        for item in mensajes_usuario
        if normalizar(
            item.get("content", "")
        ) not in SALUDOS + DESPEDIDAS + AFIRMACIONES + NEGACIONES
    ]

    lead = (
        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

    memory = lead.get(
        "conversation_memory",
        {}
    )

    user = (
        contexto
        .get("session", {})
        .get("user_profile", {})
    )

    if user.get("email") or user.get("telefono"):
        return True

    if len(mensajes_con_contenido) < 2:
        return False

    topics = lead.get(
        "topics_detected",
        []
    )

    hay_curso = bool(
        memory.get("active_course")
        or any(topic in COURSE_TOPICS for topic in topics)
    )

    subtemas = memory.get(
        "discussed_subtopics",
        []
    )

    return bool(
        hay_curso
        and (
            len(subtemas) >= 1
            or lead.get("score", 0) >= 45
            or len(mensajes_con_contenido) >= 3
            or memory.get("inferred_needs")
        )
    )


def cerrar_e_importar_sesion(
    contexto: Dict
):

    data_state = contexto.setdefault(
        "data_state",
        {}
    )

    if data_state.get(
        "imported"
    ):

        return True

    if not conversacion_util_para_dashboard(
        contexto
    ):

        return False

    data_state["active"] = False

    data_state["finished"] = True

    data_state["current_field"] = None

    data_state["closing_sent"] = True

    if not data_state.get(
        "json_saved"
    ):

        guardar_json_sesion(
            contexto
        )

    importar_dashboard(
        contexto
    )

    return bool(
        data_state.get("imported")
    )


# ============================================================
# GENERAR RESPUESTA
# ============================================================

def generar_response_llm(

    contexto: Dict,

    texto_usuario: str,

    rag_chunks
):

    respuesta = generar_respuesta_final(

        contexto=contexto,

        texto_usuario=texto_usuario,

        agentes=contexto.get(
            "active_agents",
            []
        ),

        rag_chunks=rag_chunks
    )

    return ajustar_vocabulario_comercial(
        respuesta
    )


# ============================================================
# MAIN
# ============================================================

def procesar_mensaje(
    contexto: Dict
):

    try:

        # ====================================================
        # INIT
        # ====================================================

        inicializar_contexto(
            contexto
        )

        # ====================================================
        # INPUT
        # ====================================================

        texto_usuario = limpiar_texto(

            contexto.get(
                "input",
                ""
            )
        )

        texto_normalizado = normalizar(
            texto_usuario
        )

        # ====================================================
        # HISTORY USER
        # ====================================================

        actualizar_historial(

            contexto,

            "user",

            texto_usuario
        )

        # ====================================================
        # MEMORY
        # ====================================================

        memory = (

            contexto["session"]
            ["lead_profile"]
            ["conversation_memory"]
        )

        registrar_turno_usuario(
            contexto,
            texto_usuario
        )

        # ====================================================
        # COMPROBAR CIERRE DEFINITIVO
        # ====================================================

        # Si la captura de datos ya ha finalizado y ya se ha enviado
        # el mensaje de cierre, no reactivar la conversación. Devuelve
        # siempre una despedida cordial independientemente de la entrada,
        # salvo que el usuario emita un comando de reinicio. Esto evita
        # que el LLM vuelva a lanzar respuestas largas o preguntas una vez
        # concluido el registro de datos.
        data_state = contexto.get("data_state", {})

        # Detectar comandos de reinicio. Importamos aquí de manera
        # diferida para no crear una dependencia circular al inicio del
        # módulo. Sólo se evaluará si ya existe data_state.
        try:
            from backend.services.agents.data import detectar_reset  # type: ignore
        except Exception:
            detectar_reset = None

        if (
            data_state.get("finished")
            and data_state.get("closing_sent")
        ):
            # Si el usuario envía un comando de reinicio, permitimos
            # reiniciar la conversación como una nueva sesión de captura.
            if detectar_reset is not None and detectar_reset(texto_normalizado):
                # Restablece data_state; la función reset se ejecutará cuando
                # el agente de datos lo evalúe en la siguiente iteración.
                pass
            else:
                if es_despedida(
                    texto_normalizado
                ):

                    respuesta_final = "¡Hasta pronto! 😊"

                    contexto["close_chat"] = True

                else:

                    respuesta_final = "¡Ha sido un placer ayudarte! 😊"

                contexto["response"] = respuesta_final
                actualizar_historial(
                    contexto,
                    "assistant",
                    respuesta_final
                )

                cerrar_e_importar_sesion(
                    contexto
                )

                return contexto

        if (
            data_state.get("finished")
            and es_despedida(texto_normalizado)
        ):

            respuesta_final = "¡Hasta pronto! 😊"

            contexto["response"] = respuesta_final

            contexto["close_chat"] = True

            data_state["closing_sent"] = True

            actualizar_historial(
                contexto,
                "assistant",
                respuesta_final
            )

            cerrar_e_importar_sesion(
                contexto
            )

            return contexto

        if es_aplazamiento_datos(
            texto_usuario
        ):

            limpiar_cta_captura(
                contexto
            )

            memory["data_capture_deferred"] = True

            if data_state.get("active"):

                cancelar_captura_activa(
                    contexto
                )

                respuesta = (
                    "Perdona, tienes razón 😊 Paro la recogida de datos "
                    "y seguimos hablando para orientarte mejor. "
                    "¿Qué quieres saber ahora?"
                )

                contexto["response"] = respuesta

                actualizar_historial(
                    contexto,
                    "assistant",
                    respuesta
                )

                return contexto

            if not quiere_mas_informacion(
                texto_usuario
            ):

                respuesta = (
                    "Sin problema 😊 Seguimos hablando sin pedirte datos. "
                    "Puedo orientarte sobre DAM, Administración y Finanzas, "
                    "Asistente Bucodental, salidas laborales, prácticas o salarios. "
                    "¿Qué te interesa más?"
                )

                contexto["response"] = respuesta

                actualizar_historial(
                    contexto,
                    "assistant",
                    respuesta
                )

                return contexto

        if debe_iniciar_captura(
            contexto,
            texto_usuario
        ):

            marcar_cta_captura(
                contexto
            )

            datos = procesar_datos(
                contexto
            )

            if datos.get("message"):

                respuesta = datos.get(
                    "message"
                )

                contexto["response"] = respuesta

                if "data" not in contexto["active_agents"]:

                    contexto["active_agents"].append(
                        "data"
                    )

                actualizar_historial(
                    contexto,
                    "assistant",
                    respuesta
                )

                return contexto

        if (
            hay_cta_captura_pendiente(contexto)
            and quiere_mas_informacion(texto_usuario)
        ):

            aplazar_reoferta_datos(
                contexto
            )

            limpiar_cta_captura(
                contexto
            )

        if (
            hay_cta_captura_pendiente(contexto)
            and es_negacion(texto_normalizado)
        ):

            aplazar_reoferta_datos(
                contexto
            )

            limpiar_cta_captura(
                contexto
            )

            respuesta = (
                "Sin problema 😊 Podemos seguir hablando de DAM, "
                "Administración y Finanzas, Asistente Bucodental, salidas laborales, prácticas o salarios. "
                "¿Sobre qué tema quieres que sigamos?"
            )

            contexto["response"] = respuesta

            memory["last_response"] = respuesta

            actualizar_historial(
                contexto,
                "assistant",
                respuesta
            )

            return contexto

        if es_negacion(
            texto_normalizado
        ):

            aplazar_reoferta_datos(
                contexto,
                extra_turnos=2
            )

            limpiar_cta_captura(
                contexto
            )

            respuesta = (
                "Sin problema 😊 Seguimos sin pedirte datos. "
                "Podemos cambiar de tema, comparar ciclos o profundizar en lo que ya estábamos viendo. "
                "¿Sobre qué quieres seguir?"
            )

            contexto["response"] = respuesta

            memory["last_response"] = respuesta

            actualizar_historial(
                contexto,
                "assistant",
                respuesta
            )

            return contexto

        if es_despedida(
            texto_normalizado
        ):

            respuesta = "¡Hasta pronto! 😊"

            contexto["response"] = respuesta

            contexto["close_chat"] = True

            actualizar_historial(
                contexto,
                "assistant",
                respuesta
            )

            cerrar_e_importar_sesion(
                contexto
            )

            return contexto

        if (
            data_state.get("active")
            and not data_state.get("finished")
            and es_cambio_informativo_durante_captura(texto_usuario)
        ):

            cancelar_captura_activa(
                contexto
            )

            memory["data_capture_deferred"] = True

            memory["data_capture_blocked_until_turn"] = (
                memory.get("turn_count", 0) + 1
            )

        if (
            data_state.get("active")
            and not data_state.get("finished")
        ):

            datos = procesar_datos(
                contexto
            )

            if datos.get("message"):

                respuesta = datos.get(
                    "message"
                )

                contexto["response"] = respuesta

                if "data" not in contexto["active_agents"]:

                    contexto["active_agents"].append(
                        "data"
                    )

                actualizar_historial(

                    contexto,

                    "assistant",

                    respuesta
                )

                data_state = contexto.get(
                    "data_state",
                    {}
                )

                if (

                    data_state.get(
                        "finished"
                    )

                    and not data_state.get(
                        "imported"
                    )
                ):

                    guardar_json_sesion(
                        contexto
                    )

                    importar_dashboard(
                        contexto
                    )

                return contexto

        # ====================================================
        # SALUDO
        # ====================================================

        if (

            not memory.get(
                "greeting_sent"
            )

            and es_saludo(
                texto_normalizado
            )
        ):

            memory[
                "greeting_sent"
            ] = True

            respuesta = construir_saludo()

            contexto["response"] = respuesta

            actualizar_historial(

                contexto,

                "assistant",

                respuesta
            )

            return contexto

        # ====================================================
        # DESPEDIDA
        # ====================================================

        if es_despedida(
            texto_normalizado
        ):

            respuesta = (
                "¡Ha sido un placer ayudarte! 😊"
            )

            contexto["response"] = respuesta

            actualizar_historial(

                contexto,

                "assistant",

                respuesta
            )

            return contexto

        # ====================================================
        # INTENT
        # ====================================================

        intent = clasificar_intencion_ia(
            texto_usuario
        )

        contexto["intent"] = intent

        contexto["active_agents"].append(
            "intent_classifier"
        )

        # ====================================================
        # QUALIFICATION
        # ====================================================

        qualification = procesar_qualification(
            contexto
        )

        contexto["qualification"] = qualification

        contexto["active_agents"].append(
            "qualification"
        )

        # ====================================================
        # COMMERCIAL
        # ====================================================

        comercial = procesar_comercial(
            contexto
        )

        contexto["commercial"] = comercial

        contexto["active_agents"].append(
            "commercial"
        )

        # ====================================================
        # DATA
        # ====================================================

        datos = procesar_datos(
            contexto
        )

        # ====================================================
        # CIERRE DE CONVERSACIÓN TRAS CAPTURA DE DATOS
        # ====================================================
        # Si la captura de datos ha finalizado, ya se han pedido los datos
        # y el agente de datos no devuelve un nuevo mensaje, enviamos una
        # despedida automática. De este modo, la conversación se cierra
        # cordialmente y evitamos reactivar el flujo una vez completado
        # el registro de datos.
        if not datos.get("message"):
            data_state = contexto.get(
                "data_state",
                {}
            )
            if (
                data_state.get("finished")
                and not data_state.get("closing_sent", False)
            ):
                respuesta_cierre = (
                    "¡Ha sido un placer ayudarte! 😊"
                )
                contexto["response"] = respuesta_cierre
                data_state["closing_sent"] = True
                actualizar_historial(
                    contexto,
                    "assistant",
                    respuesta_cierre
                )
                return contexto

        if datos.get("message"):

            respuesta = datos.get(
                "message"
            )

            contexto["response"] = respuesta

            contexto["active_agents"].append(
                "data"
            )

            actualizar_historial(

                contexto,

                "assistant",

                respuesta
            )

            # ================================================
            # GUARDAR JSON + IMPORTAR LEAD
            # ================================================

            data_state = contexto.get(
                "data_state",
                {}
            )

            if (

                data_state.get(
                    "finished"
                )

                and not data_state.get(
                    "imported"
                )
            ):

                guardar_json_sesion(
                    contexto
                )

                importar_dashboard(
                    contexto
                )

            return contexto

        # ====================================================
        # INFORMATIVE
        # ====================================================

        informative = procesar_informativo(
            contexto
        )

        contexto["informative"] = informative

        contexto["active_agents"].append(
            "informative"
        )

        rag_chunks = informative.get(
            "rag_chunks",
            []
        )

        # ====================================================
        # RESPONSE LLM
        # ====================================================

        respuesta = generar_response_llm(

            contexto=contexto,

            texto_usuario=texto_usuario,

            rag_chunks=rag_chunks
        )

        turnos_usuario = memory.get(
            "turn_count",
            0
        )

        ultimo_reofrecimiento = memory.get(
            "last_data_reoffer_turn",
            0
        )

        reoferta_madura_mostrada = False

        if (
            memory.get("data_capture_deferred")
            and puede_ofrecer_captura(contexto)
            and not hay_cta_captura_pendiente(contexto)
            and turnos_usuario - ultimo_reofrecimiento >= 2
        ):

            respuesta_base = quitar_pregunta_final(
                respuesta
            )

            respuesta = unir_respuesta_cta(
                respuesta_base,
                (
                    "Con lo que hemos visto, un comercial puede ampliar la información de los ciclos que te interesan "
                    "y resolver tus dudas con más detalle. ¿Quieres que te pida unos datos para que el comercial te contacte?"
                )
            )

            marcar_cta_captura(
                contexto
            )

            memory["last_data_reoffer_turn"] = turnos_usuario

            reoferta_madura_mostrada = True

        # ====================================================
        # HOOK COMERCIAL
        # ====================================================

        hook = comercial.get(
            "hook"
        )

        hook_compacto = (
            compactar_cta(hook)
            if hook
            else None
        )

        hook_mostrado = False

        if (
            hook_compacto
            and not reoferta_madura_mostrada
        ):

            respuesta_base = quitar_pregunta_final(
                respuesta
            ) if "?" in respuesta else respuesta

            respuesta = unir_respuesta_cta(
                respuesta_base,
                hook_compacto
            )

            hook_mostrado = True

        elif (
            not reoferta_madura_mostrada
            and puede_ofrecer_captura(contexto)
            and not hay_cta_captura_pendiente(contexto)
            and turnos_usuario - ultimo_reofrecimiento >= 2
        ):

            respuesta_base = quitar_pregunta_final(
                respuesta
            )

            respuesta = unir_respuesta_cta(
                respuesta_base,
                (
                    "Con lo que hemos visto, un comercial puede ampliar la información de los ciclos que te interesan "
                    "y resolver tus dudas con más detalle. ¿Quieres que te pida unos datos para que el comercial te contacte?"
                )
            )

            hook_mostrado = True
            memory["last_data_reoffer_turn"] = turnos_usuario

        if hook_mostrado:

            marcar_cta_captura(
                contexto
            )

        # ====================================================
        # RESPONSE
        # ====================================================

        contexto["response"] = respuesta

        # ====================================================
        # MEMORY UPDATE
        # ====================================================

        memory[
            "last_user_message"
        ] = texto_usuario

        memory[
            "last_response"
        ] = respuesta

        marcar_cta_desde_respuesta(
            contexto,
            respuesta
        )

        if intent.get("topics"):

            memory[
                "last_topic"
            ] = intent["topics"][0]

        # ====================================================
        # HISTORY ASSISTANT
        # ====================================================

        actualizar_historial(

            contexto,

            "assistant",

            respuesta
        )

        # ====================================================
        # OUTPUT FINAL
        # ====================================================

        return contexto

    except Exception as e:

        print(
            "\n❌ ERROR ORCHESTRATOR"
        )

        print(str(e))

        contexto["response"] = (
            "Ahora mismo estoy teniendo "
            "un pequeño problema técnico 😅"
        )

        return contexto
