# ============================================================
# CONVERSATION POLICY - SHARED CHAT DECISION RULES
# ============================================================

from __future__ import annotations

from typing import Dict, List
import re
import unicodedata

from backend.services.agents.fp_catalog import detectar_cursos
from backend.services.agents.fp_catalog import detectar_curso_principal


def limpiar_texto(texto: str) -> str:
    if not texto:
        return ""

    texto = texto.strip()
    texto = re.sub(r"\s+", " ", texto)
    return texto


def normalizar(texto: str) -> str:
    texto = limpiar_texto(texto).lower()
    texto = "".join(
        char
        for char in unicodedata.normalize("NFD", texto)
        if unicodedata.category(char) != "Mn"
    )
    return texto


def obtener_lead(contexto: Dict) -> Dict:
    return (
        contexto
        .get("session", {})
        .get("lead_profile", {})
    )


def obtener_memoria(contexto: Dict) -> Dict:
    lead = obtener_lead(contexto)

    if "conversation_memory" not in lead:
        lead["conversation_memory"] = {}

    return lead["conversation_memory"]


def mensajes_usuario(contexto: Dict) -> List[Dict]:
    return [
        item
        for item in contexto.get("history", [])
        if item.get("role") == "user"
    ]


def numero_turnos_usuario(contexto: Dict) -> int:
    return len(mensajes_usuario(contexto))


def es_afirmacion(texto: str) -> bool:
    texto = normalizar(texto)
    afirmaciones = {
        "si",
        "sí",
        "si por favor",
        "sí por favor",
        "vale",
        "ok",
        "okey",
        "claro",
        "dale",
        "venga",
        "venga si",
        "venga sí",
        "va",
        "perfecto",
        "adelante",
        "me parece bien",
        "por supuesto",
        "ahora si",
        "ahora sí",
        "si quiero",
        "sí quiero",
        "quiero",
    }

    return texto in afirmaciones or texto.startswith(
        (
            "si ",
            "sí ",
            "vale ",
            "venga ",
            "adelante ",
        )
    )


def es_despedida(texto: str) -> bool:
    texto = normalizar(texto)
    return any(
        patron in texto
        for patron in [
            "adios",
            "hasta luego",
            "nos vemos",
            "bye",
        ]
    )


def es_peticion_explicita_datos(texto: str) -> bool:
    texto = normalizar(texto)
    return any(
        patron in texto
        for patron in [
            "quiero inscribirme",
            "quiero matricularme",
            "quiero apuntarme",
            "me quiero inscribir",
            "me quiero matricular",
            "me quiero apuntar",
            "inscribirme ya",
            "matricularme ya",
            "apuntarme ya",
            "quiero que me llame",
            "quiero que me llamen",
            "llamame",
            "contactadme",
            "contactame",
            "hablar con un comercial",
            "hablar con un asesor",
            "que me contacte un comercial",
            "que me contacte un asesor",
        ]
    )


def es_aplazamiento_datos(texto: str) -> bool:
    texto = normalizar(texto)

    if any(
        patron in texto
        for patron in [
            "todavia no",
            "aun no",
            "de momento no",
            "por ahora no",
            "ahora no",
            "no todavia",
            "no quiero inscribirme",
            "no quiero matricularme",
            "no quiero apuntarme",
            "te he dicho que no",
            "he dicho que no",
            "ya te he dicho que no",
            "no me pidas datos",
        ]
    ):
        return True

    if texto.startswith("no ") and quiere_mas_informacion(texto):
        return True

    return False


def quiere_mas_informacion(texto: str) -> bool:
    texto = normalizar(texto)

    if detectar_cursos(
        texto
    ):
        return True

    if any(
        patron in texto
        for patron in [
            "quiero saber mas",
            "saber mas",
            "cuentame mas",
            "dime mas",
            "hablame",
            "explicame",
            "salidas laborales",
            "salidas",
            "empleabilidad",
            "trabajo",
            "salario",
            "salarios",
            "practicas",
            "backend",
            "frontend",
            "dam",
            "administracion",
            "administracion y finanzas",
            "finanzas",
            "bucodental",
            "dental",
            "higienista",
            "asistente bucodental",
        ]
    ):
        return True

    return bool(
        re.search(r"\bia\b|inteligencia artificial", texto)
    )


def detectar_necesidades(contexto: Dict, texto: str) -> None:
    texto_norm = normalizar(texto)
    memory = obtener_memoria(contexto)
    necesidades = memory.setdefault("inferred_needs", [])

    mapa = {
        "interes_dam": [
            "dam",
            "desarrollo de aplicaciones multiplataforma",
            "programacion",
            "backend",
            "frontend",
            "bases de datos",
        ],
        "interes_administracion_finanzas": [
            "administracion",
            "administracion y finanzas",
            "finanzas",
            "contabilidad",
            "fiscalidad",
            "recursos humanos",
        ],
        "interes_asistente_bucodental": [
            "asistente bucodental",
            "higiene bucodental",
            "bucodental",
            "dental",
            "odontologia",
            "higienista",
        ],
        "mejorar_salario": ["ganar mas", "salario", "salarios", "sueldo", "pobre"],
        "salidas_laborales": ["salidas", "empleabilidad", "trabajo", "empleo"],
        "practica_real": ["proyectos", "practicas", "portfolio", "experiencia"],
        "backend": ["backend", "api", "bases de datos", "servidor"],
        "frontend": ["frontend", "web", "react", "javascript"],
        "ia": ["ia", "inteligencia artificial", "automatizacion"],
    }

    for necesidad, claves in mapa.items():
        if necesidad == "ia":
            encontrado = bool(
                re.search(r"\bia\b|inteligencia artificial", texto_norm)
            )
        else:
            encontrado = any(clave in texto_norm for clave in claves)

        if encontrado:
            if necesidad not in necesidades:
                necesidades.append(necesidad)


def registrar_turno_usuario(contexto: Dict, texto: str) -> None:
    memory = obtener_memoria(contexto)
    turnos = numero_turnos_usuario(contexto)

    memory["turn_count"] = turnos
    memory["last_user_message"] = texto

    detectar_necesidades(contexto, texto)

    if es_aplazamiento_datos(texto):
        memory["data_capture_deferred"] = True
        memory["data_capture_deferred_turn"] = turnos
        memory["data_capture_blocked_until_turn"] = turnos + 2
        memory["cta_sent"] = False
        memory["cta_type"] = None


def puede_ofrecer_captura(contexto: Dict) -> bool:
    memory = obtener_memoria(contexto)
    lead = obtener_lead(contexto)
    turnos = numero_turnos_usuario(contexto)
    score = lead.get("score", 0)
    curso_activo = memory.get("active_course") or detectar_curso_principal(
        lead.get("topics_detected", [])
    )
    subtemas_por_curso = memory.get("course_subtopics", {})

    if curso_activo in subtemas_por_curso:
        subtemas_tratados = subtemas_por_curso.get(
            curso_activo,
            []
        )
    else:
        subtemas_tratados = memory.get("discussed_subtopics", [])

    if not curso_activo or curso_activo == "sin_curso":
        return False

    if len(subtemas_tratados) < 2:
        return False

    cambio_curso_bloqueado = memory.get(
        "course_switch_block_until_turn",
        0
    )
    if turnos <= cambio_curso_bloqueado:
        return False

    bloqueado_hasta = memory.get("data_capture_blocked_until_turn", 0)
    if turnos < bloqueado_hasta:
        return False

    if memory.get("data_capture_deferred"):
        return turnos >= bloqueado_hasta and turnos >= 6 and score >= 65

    return turnos >= 6 and score >= 70


def aplazar_reoferta_datos(
    contexto: Dict,
    extra_turnos: int = 3
) -> None:
    memory = obtener_memoria(contexto)
    turnos = numero_turnos_usuario(contexto)

    memory["data_capture_deferred"] = True
    memory["data_capture_deferred_turn"] = turnos
    memory["data_capture_blocked_until_turn"] = max(
        memory.get("data_capture_blocked_until_turn", 0),
        turnos + extra_turnos
    )
    memory["last_data_reoffer_turn"] = turnos
    memory["cta_sent"] = False
    memory["cta_type"] = None


def marcar_cta_captura(contexto: Dict) -> None:
    memory = obtener_memoria(contexto)
    memory["cta_sent"] = True
    memory["cta_type"] = "data_capture"
    memory["cta_turn"] = numero_turnos_usuario(contexto)
    memory["dismissed_contact_response"] = None


def limpiar_cta_captura(contexto: Dict) -> None:
    memory = obtener_memoria(contexto)
    if respuesta_anterior_ofrece_contacto(contexto):
        memory["dismissed_contact_response"] = memory.get("last_response", "")
    memory["cta_sent"] = False
    memory["cta_type"] = None


def hay_cta_captura_pendiente(contexto: Dict) -> bool:
    memory = obtener_memoria(contexto)
    return (
        memory.get("cta_type") == "data_capture"
        and bool(memory.get("cta_sent"))
    ) or respuesta_anterior_ofrece_contacto(contexto)


def respuesta_anterior_ofrece_contacto(contexto: Dict) -> bool:
    memory = obtener_memoria(contexto)
    respuesta_original = memory.get("last_response", "")

    if not respuesta_original:
        return False

    if memory.get("dismissed_contact_response") == respuesta_original:
        return False

    respuesta = normalizar(respuesta_original)

    if "?" not in respuesta or "quieres" not in respuesta:
        return False

    acciones_contacto = [
        "te pida unos datos",
        "pedirte unos datos",
        "pida tus datos",
        "pedirte tus datos",
        "ponerte en contacto",
        "ponga en contacto",
        "conectarte",
        "te conecte",
        "te contacte",
        "contacte contigo",
        "llamarte",
        "te llame",
        "revisar tu caso",
    ]

    actores_contacto = [
        "comercial",
        "comerciales",
        "asesor",
        "asesores",
        "equipo",
    ]

    return any(
        accion in respuesta
        for accion in acciones_contacto
    ) and (
        any(actor in respuesta for actor in actores_contacto)
        or "datos" in respuesta
        or "revisar tu caso" in respuesta
    )


def debe_iniciar_captura(contexto: Dict, texto: str) -> bool:
    if es_aplazamiento_datos(texto):
        return False

    if es_peticion_explicita_datos(texto):
        return True

    if quiere_mas_informacion(texto):
        return False

    return hay_cta_captura_pendiente(contexto) and es_afirmacion(texto)


def cancelar_captura_activa(contexto: Dict) -> None:
    data_state = contexto.get("data_state", {})
    data_state["active"] = False
    data_state["finished"] = False
    data_state["current_field"] = None

    limpiar_cta_captura(contexto)
