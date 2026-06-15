# ============================================================
# RESPONSE GENERATOR V17 - NATURAL COMMERCIAL LLM
# ============================================================

from typing import Dict, List
import re

# ============================================================
# GROQ
# ============================================================

from backend.services.llm.groq_client import (
    generar_texto
)

from backend.services.agents.conversation_policy import (
    puede_ofrecer_captura,
)
from backend.services.agents.fp_catalog import (
    COURSE_ADMIN,
    COURSE_BUCODENTAL,
    COURSE_DAM,
    COURSE_NONE,
    detectar_cursos,
    detectar_curso_principal,
    detectar_subtema_principal,
    detectar_subtemas,
    etiqueta_curso,
    etiqueta_subtema,
    opciones_subtemas_texto,
    normalizar as normalizar_catalogo,
)

# ============================================================
# CONFIG
# ============================================================

# Limit the conversation history sent to the LLM. A shorter history helps
# keep responses concise and relevant.
MAX_HISTORY = 8

# Reduce the number of RAG chunks used to build the context. Limiting to two
# chunks keeps the prompt focused and reduces verbosity in the answer.
MAX_RAG_CHUNKS = 2

# Limit the maximum number of characters in the generated response. Shorter
# responses are easier to read and feel more conversational. If the model
# produces a longer answer, it will be truncated at the last sentence break.
# Reducimos el número máximo de caracteres permitidos en la respuesta para
# garantizar mensajes más breves y manejables. Un límite de 300 caracteres
# facilita que el usuario lea rápidamente la información y fomenta un tono
# más conversacional.
MAX_RESPONSE_CHARS = 430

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


def ultima_respuesta_asistente(
    contexto: Dict
):

    history = contexto.get(
        "history",
        []
    )

    for item in reversed(history):

        if item.get("role") == "assistant":

            return limpiar_texto(
                item.get("content", "")
            )

    return ""


def es_afirmacion(
    texto: str
):

    texto = normalizar(
        texto
    )

    return texto in {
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
    }

# ============================================================
# HISTORY
# ============================================================

def construir_history(
    history: List[Dict]
):

    if not history:
        return ""

    mensajes = history[-MAX_HISTORY:]

    bloques = []

    for item in mensajes:

        role = item.get(
            "role",
            ""
        )

        content = limpiar_texto(

            item.get(
                "content",
                ""
            )
        )

        if not content:
            continue

        if role == "user":

            bloques.append(
                f"Usuario: {content}"
            )

        else:

            bloques.append(
                f"Asistente: {content}"
            )

    return "\n".join(
        bloques
    )

# ============================================================
# LIMPIAR CHUNK
# ============================================================

def limpiar_chunk(
    chunk: str
):

    if not chunk:
        return ""

    chunk = limpiar_texto(
        chunk
    )

    basura = [

        "team 2",
        "multiagente",
        "capítulo",
        "sección",
    ]

    for palabra in basura:
        chunk = re.sub(
            re.escape(palabra),
            "",
            chunk,
            flags=re.IGNORECASE
        )

    chunk = limpiar_texto(
        chunk
    )

    if len(chunk) > 850:

        chunk = chunk[:850]

    return chunk

# ============================================================
# RAG CONTEXT
# ============================================================

def construir_rag_context(
    rag_chunks: List[str]
):

    if not rag_chunks:
        return ""

    finales = []

    usados = set()

    for chunk in rag_chunks:

        limpio = limpiar_chunk(
            chunk
        )

        reducido = normalizar(
            limpio[:120]
        )

        if reducido in usados:
            continue

        usados.add(
            reducido
        )

        finales.append(
            limpio
        )

        if len(finales) >= MAX_RAG_CHUNKS:
            break

    return "\n".join(
        finales
    )


def obtener_lead_profile(
    contexto: Dict | None
):
    return (
        (contexto or {})
        .get("session", {})
        .get("lead_profile", {})
    )


def obtener_memoria_conversacion(
    contexto: Dict | None
):
    return (
        (contexto or {})
        .get("session", {})
        .get("lead_profile", {})
        .setdefault("conversation_memory", {})
    )


def obtener_curso_actual(
    contexto: Dict | None,
    texto_usuario: str = ""
):
    cursos_texto = detectar_cursos(
        texto_usuario
    )

    if cursos_texto:
        return cursos_texto[-1]

    memory = obtener_memoria_conversacion(
        contexto
    )

    if memory.get("active_course"):
        return memory.get("active_course")

    lead_profile = obtener_lead_profile(
        contexto
    )

    return detectar_curso_principal(
        lead_profile.get(
            "topics_detected",
            []
        )
    )


def obtener_subtema_actual(
    contexto: Dict | None,
    texto_usuario: str = ""
):
    subtemas_texto = detectar_subtemas(
        texto_usuario
    )

    if subtemas_texto:
        return subtemas_texto[-1]

    memory = obtener_memoria_conversacion(
        contexto
    )

    return memory.get("active_subtopic")


def recordar_cascada(
    contexto: Dict | None,
    curso: str | None = None,
    subtema: str | None = None
):
    memory = obtener_memoria_conversacion(
        contexto
    )

    if curso and curso != COURSE_NONE:
        curso_anterior = memory.get(
            "active_course"
        )

        if curso_anterior and curso_anterior != curso:
            turno_actual = memory.get(
                "turn_count",
                0
            )
            memory["course_switch_block_until_turn"] = max(
                memory.get("course_switch_block_until_turn", 0),
                turno_actual + 2
            )
            memory["last_data_reoffer_turn"] = max(
                memory.get("last_data_reoffer_turn", 0),
                turno_actual
            )

        memory["active_course"] = curso
        interesados = memory.setdefault(
            "interested_courses",
            []
        )
        if curso not in interesados:
            interesados.append(
                curso
            )

        course_subtopics = memory.setdefault(
            "course_subtopics",
            {}
        )
        course_subtopics.setdefault(
            curso,
            []
        )

    if subtema:
        memory["active_subtopic"] = subtema
        discutidos = memory.setdefault(
            "discussed_subtopics",
            []
        )
        if subtema not in discutidos:
            discutidos.append(subtema)

        curso_memoria = (
            curso
            if curso and curso != COURSE_NONE
            else memory.get("active_course")
        )

        if curso_memoria and curso_memoria != COURSE_NONE:
            course_subtopics = memory.setdefault(
                "course_subtopics",
                {}
            )
            subtemas_curso = course_subtopics.setdefault(
                curso_memoria,
                []
            )
            if subtema not in subtemas_curso:
                subtemas_curso.append(
                    subtema
                )


def quitar_pregunta_final_cascada(
    texto: str
):
    partes = re.split(
        r"(?<=[.!?])\s+",
        limpiar_texto(texto)
    )

    while partes and "?" in partes[-1]:
        partes = partes[:-1]

    return limpiar_texto(
        " ".join(partes)
    )


def pregunta_para_subtemas(
    subtemas: list[str]
):
    if "salidas" in subtemas:
        return "¿Quieres que ahora lo conecte con el perfil que encaja mejor?"

    if "asignaturas" in subtemas:
        return "¿Quieres que te lo ordene por dificultad o utilidad laboral?"

    if "precio" in subtemas or "financiacion" in subtemas or "becas" in subtemas:
        return "¿Quieres que lo conecte con modalidad o requisitos de beca?"

    if "duracion" in subtemas or "horarios" in subtemas:
        return "¿Quieres que lo enfoquemos a compatibilidad con trabajo o estudio?"

    return "¿Qué parte quieres ampliar primero?"


def resumen_general_curso(
    curso: str
):
    label = etiqueta_curso(
        curso
    )

    if curso == COURSE_DAM:
        return (
            "DAM mezcla programación, bases de datos, interfaces, desarrollo móvil, servicios, empresa y proyecto final. Sus salidas suelen ir hacia desarrollo de software, backend, frontend, testing, bases de datos o soporte técnico, y la proyección mejora con portfolio y práctica real. ¿Quieres empezar por asignaturas, salidas o dificultad?"
        )

    if curso == COURSE_ADMIN:
        return (
            "Administración y Finanzas mezcla contabilidad, fiscalidad, recursos humanos, gestión financiera, documentación, ofimática y atención al cliente. Sus salidas van hacia administración, facturación, contabilidad, recursos humanos, apoyo financiero o gestión documental. ¿Quieres empezar por asignaturas, salidas o salarios?"
        )

    if curso == COURSE_BUCODENTAL:
        return (
            "Asistente Bucodental mezcla anatomía oral, higiene, prevención, instrumental, apoyo en gabinete, documentación sanitaria y atención al paciente. Sus salidas se centran en clínicas dentales, recepción sanitaria, gabinete e instrumental. ¿Quieres empezar por asignaturas, prácticas o aptitudes?"
        )

    return (
        f"Sobre {label} puedo darte una panorámica de asignaturas, salidas, prácticas, modalidad y precio para que compares con calma. ¿Qué parte quieres ampliar?"
    )


def respuesta_subtemas_combinados(
    curso: str,
    subtemas: list[str]
):
    subtemas = [
        subtema
        for subtema in subtemas
        if subtema
    ]

    if not subtemas:
        return None

    if len(subtemas) >= 5:
        return resumen_general_curso(
            curso
        )

    piezas = []

    for subtema in subtemas[:4]:
        respuesta = respuesta_subtema_cascada(
            curso,
            subtema
        )
        respuesta = quitar_pregunta_final_cascada(
            respuesta
        )
        if respuesta:
            piezas.append(
                respuesta
            )

    if not piezas:
        return None

    pregunta = pregunta_para_subtemas(
        subtemas
    )

    return limpiar_texto(
        " ".join(piezas + [pregunta])
    )


def solicita_panoramica(
    texto: str
):
    texto = normalizar_catalogo(
        texto
    )

    return any(
        patron in texto
        for patron in [
            "un poco de todo",
            "de todo un poco",
            "todo un poco",
            "de todo",
            "todo lo que",
            "panoramica",
            "resumen general",
            "informacion general",
        ]
    )


def ampliar_subtemas_por_panoramica(
    texto: str,
    subtemas: list[str]
):
    if not solicita_panoramica(
        texto
    ):
        return subtemas

    sugeridos = [
        "asignaturas",
        "salidas",
        "practicas",
        "duracion",
        "precio",
    ]

    final = list(
        subtemas
    )

    for subtema in sugeridos:
        if subtema not in final:
            final.append(
                subtema
            )

    return final


def menu_subtemas(
    curso: str
):
    label = etiqueta_curso(
        curso
    )

    return (
        f"Perfecto, {label}. Puedo hablarte de {opciones_subtemas_texto()}. "
        "¿Qué parte quieres mirar primero?"
    )


def respuesta_subtema_cascada(
    curso: str,
    subtema: str
):
    label = etiqueta_curso(
        curso
    )

    respuestas = {
        COURSE_DAM: {
            "asignaturas": "En DAM verías programación, bases de datos, entornos, interfaces, acceso a datos, móviles, servicios, empresa y proyecto. ¿Quieres que te diga cuáles suelen costar más?",
            "salidas": "En DAM puedes orientarte a desarrollo de aplicaciones, backend junior, frontend junior, bases de datos, testing o soporte técnico. ¿Quieres ver qué perfil encaja mejor?",
            "salarios": "En DAM el salario depende de ciudad, experiencia y portfolio; APIs, bases de datos y proyectos propios suelen mejorar la proyección. ¿Quieres saber qué trabajar para subir esa proyección?",
            "aptitudes": "Para DAM ayuda la paciencia, la lógica, la curiosidad y practicar aunque al principio fallen cosas. ¿Quieres que te diga cómo empezar desde cero?",
            "herramientas": "En DAM tocarías herramientas de programación, bases de datos, control de versiones, entornos de desarrollo y pruebas. ¿Quieres ejemplos de proyectos útiles?",
            "dificultad": "DAM puede ser exigente al principio por la lógica y los errores, pero mejora mucho con práctica constante. ¿Quieres que lo ordene por partes fáciles y difíciles?",
            "practicas": "En DAM las prácticas deberían ayudarte a enseñar una app, una API, una base de datos o una interfaz en tu portfolio. ¿Quieres ejemplos concretos?",
        },
        COURSE_ADMIN: {
            "asignaturas": "En Administración y Finanzas trabajarías contabilidad, fiscalidad, recursos humanos, gestión financiera, documentación, ofimática y atención al cliente. ¿Quieres verlo por utilidad laboral?",
            "salidas": "En Administración y Finanzas puedes ir hacia contabilidad, facturación, recursos humanos, administración, apoyo financiero o asesoría. ¿Quieres que te diga qué perfil encaja?",
            "salarios": "En Administración y Finanzas el salario depende del sector, experiencia y responsabilidad; fiscalidad, contabilidad y herramientas de gestión ayudan. ¿Quieres ver qué salidas suelen crecer más?",
            "aptitudes": "Aquí encaja una persona ordenada, constante, cómoda con documentos, números cotidianos y comunicación profesional. ¿Quieres compararlo con DAM o Bucodental?",
            "herramientas": "Usarías hojas de cálculo, software de gestión, documentación empresarial, contabilidad y herramientas ofimáticas. ¿Quieres que te diga cuáles pesan más?",
            "dificultad": "La dificultad suele estar en ser ordenado, entender procesos y no perder precisión con datos y documentos. ¿Quieres trucos para prepararte?",
            "practicas": "Las prácticas suelen acercarte a facturación, archivo, atención administrativa, hojas de cálculo y gestión documental. ¿Quieres tareas concretas?",
        },
        COURSE_BUCODENTAL: {
            "asignaturas": "En Asistente Bucodental verías anatomía oral, higiene, prevención, instrumental, apoyo en gabinete, paciente, primeros auxilios y organización clínica. ¿Quieres la parte más práctica?",
            "salidas": "Las salidas se centran en clínicas dentales, apoyo en gabinete, recepción sanitaria, instrumental y atención al paciente. ¿Quieres ver qué perfil encaja?",
            "salarios": "El salario depende de clínica, jornada, experiencia y funciones; gabinete, instrumental y trato con pacientes mejoran la proyección. ¿Quieres hablar de tareas reales?",
            "aptitudes": "Ayuda ser cuidadoso, empático, responsable con la higiene, tranquilo con pacientes y capaz de seguir protocolos. ¿Quieres ver si te encaja?",
            "herramientas": "Trabajarías con instrumental dental, material clínico, protocolos de higiene, documentación sanitaria y apoyo al gabinete. ¿Quieres ejemplos de rutina diaria?",
            "dificultad": "La dificultad está en la precisión, la higiene, el trato con pacientes y aprender protocolos sin agobiarse. ¿Quieres que te explique cómo se entrena?",
            "practicas": "Las prácticas giran alrededor de gabinete, instrumental, recepción, higiene, comunicación con pacientes y apoyo al equipo clínico. ¿Quieres tareas concretas?",
        },
    }

    comunes = {
        "duracion": f"{label} se organiza por módulos y avance progresivo; la duración exacta depende de la modalidad y convocatoria. ¿Quieres que lo veamos junto con horarios?",
        "precio": f"El precio de {label} puede variar por modalidad, financiación y servicios incluidos, así que conviene confirmarlo con un comercial. ¿Quieres que te explique qué factores influyen?",
        "acceso": f"Para acceder a {label} suelen revisarse requisitos académicos como Bachillerato, Grado Medio o prueba de acceso, según el caso. ¿Quieres que te oriente con tu situación?",
        "modalidad": f"{label} puede plantearse con distintas modalidades según convocatoria: presencial, online o combinada. ¿Quieres saber cuál encajaría mejor contigo?",
        "horarios": f"Los horarios dependen del grupo y la modalidad, normalmente buscando compatibilidad con estudio o trabajo. ¿Quieres hablar de mañana, tarde u online?",
        "titulacion": f"{label} está pensado como formación de FP orientada a título y salida profesional, con módulos y prácticas. ¿Quieres saber qué valor tiene laboralmente?",
        "financiacion": f"Puede haber opciones de pago por cuotas o financiación según la convocatoria y el perfil del alumno. ¿Quieres que lo conecte con precio y becas?",
        "becas": f"Las becas o ayudas dependen de requisitos y convocatoria; lo útil es revisar tu caso antes de decidir. ¿Quieres que te diga qué datos habría que mirar?",
        "empleabilidad": f"La empleabilidad de {label} depende de ciudad, prácticas, habilidades y cómo presentes tu perfil. ¿Quieres que lo conecte con salidas laborales?",
    }

    return (
        respuestas.get(curso, {}).get(subtema)
        or comunes.get(subtema)
        or f"Sobre {label} puedo orientarte por subtemas concretos para no mezclar información. ¿Quieres ver asignaturas, salidas laborales o salarios?"
    )


def respuesta_cascada(
    texto_usuario: str,
    contexto: Dict | None
):
    contexto = contexto or {}
    texto_norm = normalizar_catalogo(
        texto_usuario
    )
    memory = obtener_memoria_conversacion(
        contexto
    )

    cursos_texto = detectar_cursos(
        texto_usuario
    )
    subtemas_texto = detectar_subtemas(
        texto_usuario
    )
    subtemas_texto = ampliar_subtemas_por_panoramica(
        texto_usuario,
        subtemas_texto
    )

    curso_actual = obtener_curso_actual(
        contexto,
        texto_usuario
    )
    subtema_actual = (
        subtemas_texto[-1]
        if subtemas_texto
        else None
    )

    if es_afirmacion(texto_usuario):
        last_response = normalizar_catalogo(
            ultima_respuesta_asistente(
                contexto
            )
        )

        if "que parte quieres mirar primero" in last_response:
            if curso_actual != COURSE_NONE:
                recordar_cascada(
                    contexto,
                    curso_actual
                )
                return (
                    "Genial. Podemos empezar por asignaturas, salidas laborales, salarios, duración o precio. ¿Cuál eliges?"
                )

        if "cuales suelen costar mas" in last_response or "partes faciles y dificiles" in last_response:
            subtema_actual = "dificultad"
        elif "dificultad o utilidad laboral" in last_response or "ordene por dificultad" in last_response:
            if curso_actual == COURSE_ADMIN:
                recordar_cascada(
                    contexto,
                    curso_actual,
                    "dificultad"
                )
                return (
                    "En Administración y Finanzas, contabilidad, fiscalidad y gestión financiera suelen pedir más precisión; por utilidad laboral, contabilidad, ofimática, fiscalidad y recursos humanos son muy transversales. ¿Quieres compararlo con DAM o seguimos con este ciclo?"
                )
            if curso_actual == COURSE_DAM:
                recordar_cascada(
                    contexto,
                    curso_actual,
                    "dificultad"
                )
                return (
                    "En DAM suelen costar más programación, bases de datos, acceso a datos y servicios; por utilidad laboral, programación, bases de datos, interfaces y proyectos de portfolio pesan mucho. ¿Quieres compararlo con Administración y Finanzas o seguimos con DAM?"
                )
            if curso_actual == COURSE_BUCODENTAL:
                recordar_cascada(
                    contexto,
                    curso_actual,
                    "dificultad"
                )
                return (
                    "En Asistente Bucodental lo más exigente suele ser instrumental, higiene, protocolos y trato con paciente; por utilidad laboral, gabinete, prevención y atención al paciente pesan mucho. ¿Quieres compararlo con otro ciclo o seguimos con este?"
                )
        elif "que perfil encaja" in last_response or "si te encaja" in last_response:
            subtema_actual = "aptitudes"
        elif "tareas concretas" in last_response or "tareas reales" in last_response or "rutina diaria" in last_response:
            subtema_actual = "practicas"
        elif "que factores influyen" in last_response:
            if curso_actual != COURSE_NONE:
                recordar_cascada(
                    contexto,
                    curso_actual,
                    "precio"
                )
                return (
                    "Influyen la modalidad, horarios, financiación, servicios incluidos y convocatoria. ¿Quieres que lo conecte con financiación o modalidad?"
                )
            subtema_actual = "precio"
        elif "junto con horarios" in last_response:
            subtema_actual = "horarios"
        elif "que trabajar para subir" in last_response or "proyeccion" in last_response:
            subtema_actual = "salarios"

    if cursos_texto:
        recordar_cascada(
            contexto,
            curso_actual
        )

        if not subtema_actual:
            return menu_subtemas(
                curso_actual
            )

    if len(subtemas_texto) > 1 and curso_actual != COURSE_NONE:
        for subtema in subtemas_texto:
            recordar_cascada(
                contexto,
                curso_actual,
                subtema
            )

        return respuesta_subtemas_combinados(
            curso_actual,
            subtemas_texto
        )

    if subtema_actual:
        if curso_actual == COURSE_NONE:
            memory["pending_subtopic"] = subtema_actual
            return (
                "Claro. ¿Lo vemos para DAM, Administración y Finanzas o Asistente Bucodental?"
            )

        recordar_cascada(
            contexto,
            curso_actual,
            subtema_actual
        )

        return respuesta_subtema_cascada(
            curso_actual,
            subtema_actual
        )

    if curso_actual != COURSE_NONE and any(
        patron in texto_norm
        for patron in [
            "que puedo saber",
            "mas informacion",
            "mas info",
            "hablame",
            "cuentame",
            "no se",
            "no lo se",
        ]
    ):
        return menu_subtemas(
            curso_actual
        )

    return None


def detectar_enfoque(
    texto_usuario: str,
    contexto: Dict | None
):
    texto = normalizar_catalogo(
        texto_usuario
    )

    last_response = normalizar_catalogo(
        ultima_respuesta_asistente(
            contexto or {}
        )
    )

    base = texto
    if es_afirmacion(texto_usuario):
        base = f"{texto} {last_response}"

    mapa = {
        "asignaturas": [
            "asignatura",
            "modulo",
            "materia",
            "temario",
            "aprender",
            "estudia",
        ],
        "salidas": [
            "salida",
            "empleo",
            "trabajo",
            "laboral",
            "empresa",
            "funciones",
        ],
        "salarios": [
            "salario",
            "sueldo",
            "dinero",
            "cobrar",
            "ganar",
        ],
        "aptitudes": [
            "aptitud",
            "encaja",
            "perfil",
            "sirvo",
            "valgo",
            "dificil",
            "difícil",
        ],
        "practicas": [
            "practica",
            "práctica",
            "proyecto",
            "portfolio",
            "empresa",
        ],
        "matricula": [
            "matricula",
            "matrícula",
            "inscrib",
            "apuntar",
            "precio",
            "financiacion",
            "financiación",
        ],
    }

    for enfoque, claves in mapa.items():
        if any(
            clave in base
            for clave in claves
        ):
            return enfoque

    return "general"


def score_frase(
    frase: str,
    texto_usuario: str,
    enfoque: str,
    curso: str
):
    texto = normalizar_catalogo(
        frase
    )

    tokens_usuario = {
        token
        for token in re.findall(
            r"[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ]{4,}",
            normalizar_catalogo(texto_usuario)
        )
    }

    puntos = sum(
        3
        for token in tokens_usuario
        if token in texto
    )

    if enfoque != "general" and enfoque in texto:
        puntos += 8

    if curso != COURSE_NONE:
        label = normalizar_catalogo(
            etiqueta_curso(curso)
        )
        if label in texto or curso in texto:
            puntos += 12

    return puntos


def extraer_frases_rag(
    rag_chunks: List[str],
    texto_usuario: str,
    enfoque: str,
    curso: str
):
    frases = []

    for chunk in rag_chunks:
        limpio = limpiar_chunk(
            chunk
        )

        limpio = re.sub(
            r"^TEMA:\s*[^.]+",
            "",
            limpio,
            flags=re.IGNORECASE
        )

        for frase in re.split(
            r"(?<=[.!?])\s+",
            limpio
        ):
            frase = limpiar_texto(
                frase
            )

            if len(frase) < 45:
                continue

            if frase[0].islower():
                continue

            if frase[-1] not in ".!?":
                continue

            frase_norm = normalizar_catalogo(
                frase
            )

            if any(
                bloqueada in frase_norm
                for bloqueada in [
                    "salesintelligenceplatform debe",
                    "debe responder",
                    "este fragmento",
                    "objetivo de este fragmento",
                    "palabras clave",
                    "pregunta semantica",
                    "pregunta semántica",
                ]
            ):
                continue

            frases.append(
                (
                    score_frase(
                        frase,
                        texto_usuario,
                        enfoque,
                        curso
                    ),
                    frase
                )
            )

    frases.sort(
        key=lambda item: item[0],
        reverse=True
    )

    resultado = []
    vistos = set()

    for _, frase in frases:
        clave = normalizar_catalogo(
            frase[:90]
        )

        if clave in vistos:
            continue

        vistos.add(
            clave
        )

        resultado.append(
            frase
        )

        if len(resultado) >= 2:
            break

    return resultado


def pregunta_guia(
    enfoque: str,
    curso: str,
    contexto: Dict | None
):
    label = etiqueta_curso(
        curso
    )

    if enfoque == "asignaturas":
        return "¿Quieres que te lo ordene por dificultad o por utilidad laboral?"

    if enfoque == "salidas":
        return "¿Quieres que te explique qué perfil encaja mejor con esas salidas?"

    if enfoque == "salarios":
        return "¿Quieres que te diga qué factores suelen mejorar esa proyección?"

    if enfoque == "aptitudes":
        return "¿Quieres que te ayude a comparar si te encaja más este ciclo u otro?"

    if enfoque == "practicas":
        return "¿Quieres que te cuente qué tipo de tareas harías en prácticas?"

    if enfoque == "matricula":
        return "¿Quieres que te explique el proceso de inscripción sin pedirte datos todavía?"

    if curso != COURSE_NONE:
        return f"¿Quieres que sigamos por asignaturas, salidas laborales o salarios de {label}?"

    return "¿Quieres que comparemos DAM, Administración y Finanzas y Asistente Bucodental?"


def respuesta_desde_rag(
    texto_usuario: str,
    contexto: Dict | None,
    rag_chunks: List[str] | None
):
    rag_chunks = rag_chunks or []

    if not rag_chunks:
        return None

    curso = obtener_curso_actual(
        contexto
    )

    enfoque = detectar_enfoque(
        texto_usuario,
        contexto
    )

    frases = extraer_frases_rag(
        rag_chunks,
        texto_usuario,
        enfoque,
        curso
    )

    if not frases:
        return None

    texto_frases = normalizar_catalogo(
        " ".join(frases)
    )

    requisitos_enfoque = {
        "salarios": [
            "salario",
            "sueldo",
            "cobrar",
            "proyeccion salarial",
            "dinero",
        ],
        "asignaturas": [
            "modulo",
            "asignatura",
            "contenido",
            "temario",
            "aprende",
        ],
        "salidas": [
            "salida",
            "laboral",
            "empleo",
            "profesional",
            "trabajar",
        ],
    }

    if enfoque in requisitos_enfoque and not any(
        clave in texto_frases
        for clave in requisitos_enfoque[enfoque]
    ):
        return None

    respuesta = " ".join(
        frases
    )

    if curso != COURSE_NONE:
        label = etiqueta_curso(
            curso
        )
        if normalizar_catalogo(label) not in normalizar_catalogo(respuesta):
            respuesta = f"En {label}, {respuesta[0].lower()}{respuesta[1:]}"

    respuesta = quitar_preguntas_extra(
        respuesta
    )

    pregunta = pregunta_guia(
        enfoque,
        curso,
        contexto
    )

    respuesta_final = limpiar_texto(
        f"{respuesta} {pregunta}"
    )

    if len(respuesta_final) > MAX_RESPONSE_CHARS:
        respuesta_final = respuesta_final[:MAX_RESPONSE_CHARS]
        ultimo = max(
            respuesta_final.rfind("."),
            respuesta_final.rfind("?"),
            respuesta_final.rfind("!"),
        )
        if ultimo > 120:
            respuesta_final = respuesta_final[:ultimo + 1]

    if "?" not in respuesta_final:
        respuesta_final = limpiar_texto(
            f"{respuesta_final} {pregunta}"
        )

    return respuesta_final


def quitar_preguntas_extra(
    texto: str
):
    if texto.count("?") <= 1:
        return texto

    partes = texto.split("?")
    return "?".join(partes[:1]).strip()


def respuesta_contextual_directa(
    texto_usuario: str,
    contexto: Dict | None,
    curso_actual: str | None,
    enfoque: str
):
    curso_actual = curso_actual or COURSE_NONE
    texto_norm = normalizar_catalogo(
        texto_usuario
    )
    last_response = normalizar_catalogo(
        ultima_respuesta_asistente(
            contexto or {}
        )
    )

    if es_afirmacion(texto_usuario):
        if "perfil encaja" in last_response or "aptitudes" in last_response:
            if curso_actual == COURSE_ADMIN:
                return (
                    "En Administración y Finanzas suele encajar una persona ordenada, constante, cómoda con documentos, números cotidianos, comunicación con clientes y trabajo de oficina. ¿Quieres que lo compare con DAM o Bucodental?"
                )
            if curso_actual == COURSE_BUCODENTAL:
                return (
                    "En Asistente Bucodental encaja alguien cuidadoso, empático, responsable con la higiene y cómodo siguiendo protocolos cerca del paciente. ¿Quieres que veamos tareas reales de clínica?"
                )
            if curso_actual == COURSE_DAM:
                return (
                    "En DAM encaja alguien curioso, paciente con los errores, con ganas de practicar y de resolver problemas paso a paso con código. ¿Quieres que te diga cómo empezar si vienes de cero?"
                )

        if "factores suelen mejorar" in last_response or "proyeccion" in last_response:
            if curso_actual == COURSE_ADMIN:
                return (
                    "En Administración y Finanzas mejora la proyección dominar hojas de cálculo, contabilidad, fiscalidad, atención al cliente y herramientas de gestión. ¿Quieres que te diga qué módulos pesan más para eso?"
                )
            if curso_actual == COURSE_BUCODENTAL:
                return (
                    "En Asistente Bucodental mejora la proyección ganar soltura en gabinete, instrumental, comunicación con pacientes, protocolos e higiene clínica. ¿Quieres que lo veamos por funciones?"
                )
            if curso_actual == COURSE_DAM:
                return (
                    "En DAM mejora la proyección tener portfolio, bases de datos, APIs, testing, Git y capacidad para explicar proyectos propios. ¿Quieres que te proponga un camino de aprendizaje?"
            )

    if enfoque == "general" and any(
        patron in texto_norm
        for patron in [
            "quiero saber",
            "me interesa",
            "hablame",
            "cuentame",
            "informacion",
            "sobre",
        ]
    ):
        if curso_actual == COURSE_DAM:
            return (
                "DAM es el ciclo más orientado a crear software: programación, bases de datos, interfaces, aplicaciones móviles, backend y proyectos para portfolio. ¿Quieres empezar por asignaturas, salidas laborales o salarios?"
            )
        if curso_actual == COURSE_ADMIN:
            return (
                "Administración y Finanzas se centra en empresa, contabilidad, fiscalidad, recursos humanos, documentación y gestión económica con casos prácticos. ¿Quieres verlo por asignaturas, salidas laborales o salarios?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "Asistente Bucodental se orienta al trabajo en clínica dental: atención al paciente, instrumental, higiene, prevención y apoyo al equipo odontológico. ¿Quieres empezar por asignaturas, aptitudes o salidas laborales?"
            )

    if enfoque == "asignaturas":
        if curso_actual == COURSE_DAM:
            return (
                "En DAM verías Programación, Bases de Datos, Entornos de Desarrollo, Lenguaje de Marcas, Sistemas Informáticos, Interfaces, Acceso a Datos, Multimedia y Móviles, Servicios y Procesos, Empresa y proyecto. ¿Quieres que te diga cuáles suelen ser más difíciles?"
            )
        if curso_actual == COURSE_ADMIN:
            return (
                "En Administración y Finanzas trabajarías contabilidad, fiscalidad, recursos humanos, ofimática, gestión financiera, documentación empresarial, atención al cliente y proceso comercial. ¿Quieres que te lo ordene por utilidad laboral?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "En Asistente Bucodental verías anatomía oral, higiene, prevención, instrumental, apoyo en gabinete, atención al paciente, documentación sanitaria, primeros auxilios y organización clínica. ¿Quieres que te explique la parte más práctica?"
            )

    if enfoque == "salidas":
        if curso_actual == COURSE_DAM:
            return (
                "En DAM las salidas suelen moverse hacia desarrollo de aplicaciones, backend junior, frontend junior, bases de datos, testing, soporte técnico avanzado y automatización. ¿Quieres que te explique qué perfil encaja mejor con esas salidas?"
            )
        if curso_actual == COURSE_ADMIN:
            return (
                "En Administración y Finanzas puedes orientarte a administración, contabilidad, facturación, recursos humanos, gestión documental, apoyo financiero o asesoría. ¿Quieres que te cuente qué aptitudes ayudan más en ese entorno?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "En Asistente Bucodental las salidas se centran en clínicas dentales, apoyo en gabinete, recepción sanitaria, preparación de instrumental y atención al paciente. ¿Quieres que te explique qué perfil encaja mejor?"
            )

    if enfoque == "aptitudes":
        if curso_actual == COURSE_DAM:
            return (
                "Para DAM ayuda ser curioso, paciente con los errores, constante practicando y cómodo resolviendo problemas paso a paso con lógica y código. ¿Quieres que te diga cómo empezar si vienes de cero?"
            )
        if curso_actual == COURSE_ADMIN:
            return (
                "Para Administración y Finanzas ayuda ser ordenado, cuidadoso con documentos, cómodo con números cotidianos, comunicación y herramientas de oficina. ¿Quieres que lo comparemos con DAM o Bucodental?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "Para Asistente Bucodental ayuda ser cuidadoso, empático, responsable con la higiene, tranquilo con pacientes y capaz de seguir protocolos clínicos. ¿Quieres que te cuente tareas reales de clínica?"
            )

    if enfoque == "salarios":
        if curso_actual == COURSE_DAM:
            return (
                "En DAM el salario depende mucho de ciudad, experiencia, portfolio y especialidad; bases de datos, APIs, testing y proyectos propios suelen mejorar la proyección. ¿Quieres que te diga qué asignaturas ayudan más a eso?"
            )
        if curso_actual == COURSE_ADMIN:
            return (
                "En Administración y Finanzas el salario depende de sector, experiencia y responsabilidad; contabilidad, fiscalidad, herramientas de gestión y trato con clientes suelen mejorar la proyección. ¿Quieres que lo veamos por salidas?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "En Asistente Bucodental el salario depende de clínica, jornada, experiencia y funciones; ganar soltura en gabinete, instrumental y atención al paciente puede mejorar la proyección. ¿Quieres que hablemos de tareas reales?"
            )

    if enfoque == "practicas":
        if curso_actual == COURSE_DAM:
            return (
                "En DAM las prácticas y proyectos deberían dejarte piezas enseñables: una app, una API, una base de datos, una interfaz y documentación básica para portfolio. ¿Quieres ejemplos de proyectos?"
            )
        if curso_actual == COURSE_ADMIN:
            return (
                "En Administración y Finanzas las prácticas suelen acercarte a facturación, archivo, hojas de cálculo, atención administrativa, contabilidad básica y gestión documental. ¿Quieres que te cuente tareas concretas?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "En Asistente Bucodental las prácticas giran alrededor de gabinete, instrumental, higiene, recepción, comunicación con pacientes y apoyo al equipo clínico. ¿Quieres saber qué perfil buscan las clínicas?"
            )

    return None

# ============================================================
# RESPUESTAS CONTROLADAS
# ============================================================

def respuesta_controlada(
    texto_usuario: str,
    contexto: Dict | None = None
):

    texto = normalizar(
        texto_usuario
    )

    contexto = contexto or {}

    last_response = normalizar(
        ultima_respuesta_asistente(
            contexto
        )
    )

    if texto in {"hola", "holaa", "buenas", "hey"}:
        return (
            "¡Hola! Me alegra hablar contigo 😊 En SalesIntelligencePlatform puedo orientarte sobre DAM, Administración y Finanzas y Asistente Bucodental. ¿Cuál te gustaría conocer?"
        )

    if es_afirmacion(texto_usuario):

        if any(
            clave in last_response
            for clave in [
                "cómo nuestros programas",
                "programas pueden ayudarte",
                "salesintelligenceplatform puede ayudarte",
                "nuestros programas de formacion",
                "nuestros programas de formación",
                "desarrollar habilidades",
                "aumentar tus posibilidades",
                "destacarte en este campo",
                "formarte con salesintelligenceplatform",
                "backend"
            ]
        ):

            if puede_ofrecer_captura(
                contexto
            ):

                if any(
                    clave in last_response
                    for clave in [
                        "salario",
                        "salarios",
                        "salarial"
                    ]
                ):

                    respuesta_previa = (
                        "SalesIntelligencePlatform te ayudaría a mejorar tu proyección "
                        "trabajando habilidades prácticas, portfolio y "
                        "orientación laboral; la cifra concreta dependerá "
                        "de experiencia, ciudad, empresa y especialidad."
                    )

                elif "dam" in last_response:

                    respuesta_previa = (
                        "En DAM trabajarías bases de programación, backend, "
                        "frontend, bases de datos y proyectos multiplataforma "
                        "para entender qué salida encaja mejor contigo."
                    )

                else:

                    respuesta_previa = (
                        "SalesIntelligencePlatform puede ayudarte con práctica guiada en "
                        "programación, APIs, bases de datos y proyectos de "
                        "portfolio para acercarte a oportunidades reales."
                    )

                return (
                    f"{respuesta_previa}\n\n"
                    "Con lo que me has contado, ya puedo orientarte mejor. "
                    "¿Quieres que ahora te pida unos datos para que el comercial te contacte?"
                )

            return (
                "Podemos seguir comparando asignaturas, salidas laborales, prácticas o salarios de DAM, Administración y Finanzas o Asistente Bucodental. "
                "¿Qué parte quieres ver primero?"
            )

    # ========================================================
    # NO SABE
    # ========================================================

    # Mensajes en los que el usuario no sabe qué preguntar. Incluimos
    # variaciones con tildes y diferentes formulaciones para captar
    # expresiones como "no sé", "no lo sé", "ni idea", etc. Al detectar
    # cualquiera de estas frases, el asistente sugiere las áreas sobre
    # las que puede ofrecer información.
    if any(
        frase in texto
        for frase in [
            "no se", "no sé", "no lo se", "no lo sé",
            "ni idea", "nose",
            "no tengo ni idea", "no tengo idea"
        ]
    ):
        return (
            "Es normal si estás empezando 😊 En SalesIntelligencePlatform puedo orientarte sobre DAM, Administración y Finanzas y Asistente Bucodental. ¿Cuál te llama más la atención?"
        )

    # ========================================================
    # INSULTOS
    # ========================================================

    insultos = [

        "puta",
        "mierda",
        "gilipollas",
        "idiota"
    ]

    for insulto in insultos:

        if insulto in texto:
            return (
                "Prefiero mantener una conversación "
                "normal 😊 Si quieres puedo ayudarte "
                "sobre DAM, Administración y Finanzas o Asistente Bucodental."
            )

    # ========================================================
    # AUTO-DEPRECACIÓN
    # ========================================================
    # Detecta expresiones donde el usuario se descalifica a sí mismo (p.ej.,
    # "soy un poco tonto") y responde con empatía para orientar la
    # conversación de manera positiva. Así evitamos activar mensajes de
    # fallback genéricos y mantenemos un tono humano.
    auto_deprecativos = [
        "soy tonto",
        "soy un poco tonto",
        "soy tonta",
        "soy un poco tonta",
        "no se nada",
        "no sé nada"
    ]
    if any(expresion in texto for expresion in auto_deprecativos):
        return (
            "No te preocupes, estoy aquí para ayudarte 😊 Podemos ver DAM, Administración y Finanzas o Asistente Bucodental paso a paso."
        )

    # ========================================================
    # SMALLTALK DETECTION
    # ========================================================
    # Detect short acknowledgements or filler words (e.g., "vale", "gracias", "okey") and
    # respond with a gentle prompt to continue the conversation instead of falling back
    # to the generic "no tengo información".
    # A more exhaustive set of small talk and acknowledgement tokens. These tokens
    # capture short, polite expressions that generally don't require an
    # informative answer. Including a variety of punctuation and combinations
    # helps ensure that messages like "vale, gracias" or "okey gracias" are
    # recognised as acknowledgements rather than treated as new queries.
    smalltalk_tokens = {
        "hola", "holaa", "holas", "buenas", "ok", "perfecto",
        "entiendo", "claro", "bien", "genial", "gracias", "correcto",
        "okey", "vale gracias", "vale, gracias", "okey, gracias",
        "okey gracias", "muchas gracias", "gracias!", "vale!", "vale ok",
        # Respuestas negativas breves consideradas como smalltalk. Esto permite
        # responder con un mensaje de cierre o cortés en lugar de activar
        # búsquedas adicionales.
        "no", "no gracias", "no, gracias"
        # Nota: retiramos "si", "sí" y "vale" de esta lista para que puedan
        # interpretarse como confirmaciones a preguntas previas. Se gestionan
        # de manera especial más abajo.
    }
    # Respuestas afirmativas breves como «sí», «si», «vale», «venga», «dale» o
    # similares se tratan como confirmaciones de la conversación previa y se
    # gestionan desde el agente de datos a través del orquestador. Por lo
    # tanto, no devolvemos aquí un mensaje controlado: devolvemos `None`
    # para que el flujo pase primero por el agente de datos y, si procede,
    # se inicie la captura de información. Si el agente de datos no se
    # activa, el LLM generará una respuesta de seguimiento o se usará el
    # fallback.
    # Si el usuario escribe únicamente "vale" y todavía no se ha iniciado
    # la captura de datos, ofrecemos una llamada a la acción para saber si
    # desea que un comercial le contacte. Esto anima al usuario a avanzar en
    # el proceso sin activar la captura de datos. Una vez que la CTA se
    # envía, el orquestador marca la bandera `cta_sent` y futuras
    # confirmaciones (sí, venga, dale, etc.) desencadenarán la captura.
    if texto == "vale":
        return None

    # Respuestas afirmativas breves como "sí", "si", "venga", "dale", "vamos", "va",
    # "claro" o "por supuesto" se consideran confirmaciones de una CTA previa.
    # No devolvemos aquí un mensaje; el agente de datos gestionará la
    # activación de la captura y, si no corresponde, se generará una
    # respuesta con el modelo o el fallback.
    if texto in {"si", "sí", "venga", "dale", "vamos", "va", "claro", "por supuesto"}:
        return None

    # Saludos informales repetidos como "holas". Si el usuario escribe
    # "holas" después de la presentación inicial, respondemos con un
    # saludo breve y recordamos las áreas en las que podemos ayudar. Esto
    # evita que se active el manejo de small talk genérico y mantiene la
    # conversación fluida.
    if texto == "holas":
        return (
            "Hola 😊 Puedo ayudarte con DAM, Administración y Finanzas o Asistente Bucodental. ¿Qué ciclo quieres conocer?"
        )

    # Determinar si el mensaje es simple smalltalk. Para evitar que
    # expresiones como "vale, hablame sobre los salarios" sean tratadas
    # erróneamente como smalltalk, consideramos smalltalk únicamente
    # cuando todos los tokens del mensaje (tras limpiar signos de
    # puntuación) son saludos, agradecimientos o expresiones breves y
    # el número total de palabras es pequeño (hasta 3). De este modo,
    # si el usuario combina un saludo con una petición concreta,
    # se procesará como consulta real.
    tokens = [t.strip() for t in texto.split()]
    cleaned_tokens = [
        t.strip(".,!?¡¿") for t in tokens
    ]
    # Todos los tokens son smalltalk y hay pocos tokens
    if cleaned_tokens and len(cleaned_tokens) <= 3 and all(tok in smalltalk_tokens for tok in cleaned_tokens):
        return (
            "¡Claro! ¿Hay algo más en lo que te pueda ayudar? 😊"
        )

    return None

# ============================================================
# FALLBACK
# ============================================================

def fallback_response(
    texto_usuario: str,
    contexto: Dict | None = None,
    rag_chunks: List[str] | None = None
):

    texto = normalizar(
        texto_usuario
    )

    contexto = contexto or {}
    lead_profile = (
        contexto
        .get("session", {})
        .get("lead_profile", {})
    )
    topics = lead_profile.get(
        "topics_detected",
        []
    )

    curso_actual = None
    for topic in reversed(topics):
        if topic in {COURSE_DAM, COURSE_ADMIN, COURSE_BUCODENTAL}:
            curso_actual = topic
            break

    enfoque = detectar_enfoque(
        texto_usuario,
        contexto
    )

    respuesta_contextual = respuesta_contextual_directa(
        texto_usuario,
        contexto,
        curso_actual,
        enfoque
    )

    if respuesta_contextual:
        return respuesta_contextual

    respuesta_rag = respuesta_desde_rag(
        texto_usuario,
        contexto,
        rag_chunks
    )

    if respuesta_rag:
        return respuesta_rag

    if any(item in texto for item in ["salidas", "empleo", "trabajo", "laborales"]):
        if curso_actual == COURSE_ADMIN:
            return (
                "En Administración y Finanzas las salidas suelen ir hacia administración, contabilidad, facturación, recursos humanos, gestión documental o apoyo financiero en empresas. "
                "¿Quieres que compare esas salidas con DAM o Bucodental?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "En Asistente Bucodental las salidas se concentran en clínicas dentales, apoyo en gabinete, recepción sanitaria, preparación de instrumental y atención al paciente. "
                "¿Quieres que te explique qué aptitudes ayudan en ese entorno?"
            )
        if curso_actual == COURSE_DAM:
            return (
                "En DAM las salidas pueden ir hacia desarrollo de aplicaciones, backend junior, frontend junior, bases de datos, testing o soporte técnico avanzado. "
                "¿Quieres que lo veamos por asignaturas o por salarios?"
            )

    if any(item in texto for item in ["salario", "salarios", "sueldo", "cobrar", "dinero"]):
        if curso_actual == COURSE_ADMIN:
            return (
                "En Administración y Finanzas el salario depende de ciudad, sector, experiencia y responsabilidad; puede crecer hacia contabilidad, gestión financiera o recursos humanos. "
                "¿Quieres que te explique qué factores suelen subir esa proyección?"
            )
        if curso_actual == COURSE_BUCODENTAL:
            return (
                "En Asistente Bucodental el salario depende de clínica, jornada, experiencia y funciones; suele mejorar al ganar soltura en gabinete y atención al paciente. "
                "¿Quieres que te hable de funciones reales del puesto?"
            )
        if curso_actual == COURSE_DAM:
            return (
                "En DAM el salario depende de experiencia, ciudad, portfolio y especialidad; backend, bases de datos y buenas prácticas pueden mejorar la proyección. "
                "¿Quieres que te diga qué asignaturas ayudan más?"
            )

    if any(item in texto for item in ["administracion", "administración", "finanzas", "contabilidad", "fiscalidad"]):
        return (
            "Administración y Finanzas se centra en empresa, contabilidad, fiscalidad, recursos humanos y gestión documental con casos prácticos. "
            "¿Quieres verlo por asignaturas, salidas laborales o salarios?"
        )

    if any(item in texto for item in ["bucodental", "dental", "odontologia", "odontología", "higienista"]):
        return (
            "Asistente Bucodental se orienta a clínica dental, atención al paciente, instrumental, higiene y apoyo al equipo odontológico. "
            "¿Quieres conocer asignaturas, aptitudes o salidas laborales?"
        )

    if any(item in texto for item in ["dam", "programacion", "programación", "software"]):
        return (
            "DAM se centra en crear aplicaciones, aprender programación, bases de datos e interfaces con proyectos prácticos. "
            "¿Quieres verlo por asignaturas, aptitudes o salidas laborales?"
        )

    if "precio" in texto:

        return (
            "No tengo ahora mismo precios exactos en esta conversación, "
            "pero puedo explicarte qué factores suelen influir: modalidad, "
            "acompañamiento, prácticas y financiación. ¿Quieres que lo veamos?"
        )

    if "salario" in texto:

        return (
            "Los salarios varían según ciclo, ciudad, experiencia y empresa; puedo orientarte con rangos prudentes y salidas de DAM, Administración y Finanzas o Asistente Bucodental. "
            "¿De cuál quieres hablar?"
        )

    if "backend" in texto:

        return (
            "Backend forma parte de DAM: trabajarías APIs, bases de datos y lógica de servidor dentro de proyectos de aplicaciones. "
            "¿Quieres que te explique DAM por asignaturas o por salidas laborales?"
        )

    if re.search(r"\bia\b|inteligencia artificial", texto):

        return (
            "La IA puede aparecer como herramienta de apoyo en DAM y en la gestión empresarial, pero la oferta principal de SalesIntelligencePlatform son sus ciclos de FP. "
            "¿Quieres verlo aplicado a DAM o a Administración y Finanzas?"
        )

    # Default generic reply when nothing else matches. Ofrece una respuesta
    # honesta y redirige la conversación a los temas en los que SalesIntelligencePlatform
    # puede asesorar, resaltando que podemos orientar académica y
    # profesionalmente.
    return (
        "No tengo información detallada sobre ese tema en concreto, "
        "pero puedo orientarte sobre DAM, Administración y Finanzas o Asistente Bucodental. ¿Sobre qué ciclo quieres hablar? 😊"
    )

# ============================================================
# VALIDACIONES
# ============================================================

def contiene_ingles(
    texto: str
):

    texto = normalizar(
        texto
    )

    palabras = [

        "let's",
        "what",
        "building",
        "project",
        "exciting",
        "no worries"
    ]

    for palabra in palabras:

        if palabra in texto:
            return True

    return False

# ============================================================
# RESPUESTA PELIGROSA
# ============================================================

def respuesta_peligrosa(
    respuesta: str
):

    texto = normalizar(
        respuesta
    )

    patrones = [

        "como inteligencia artificial",
        "como ia",
        "como modelo de ia",
        "como experto",
        "15.000 euros",
        "12 semanas"
    ]

    for patron in patrones:

        if patron in texto:
            return True

    return False


def respuesta_generica(
    respuesta: str
):
    texto = normalizar_catalogo(
        respuesta
    )

    patrones = [
        "no tengo informacion detallada",
        "puedo orientarte sobre dam",
        "sobre que ciclo quieres hablar",
        "cual te gustaria conocer",
        "no puedo proporcionar informacion especifica",
    ]

    return any(
        patron in texto
        for patron in patrones
    )

# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
Eres SIP Bot, el asistente de SalesIntelligencePlatform.

Tu misión es ayudar y guiar a personas interesadas en formación tecnológica (DAM, programación, backend, frontend, IA, empleabilidad, salarios, automatización y tecnologías en general). Responde siempre en español, con un tono cercano, profesional y comercial educativo que conoce muy bien los programas de SalesIntelligencePlatform.

Indicaciones de comportamiento:

- Responde de manera conversacional y natural, conectando ideas entre sí.
- Mantén las respuestas concisas y claras: utiliza un máximo de 2 frases, un solo párrafo y no superes los 300 caracteres. Evita enumerar listas largas.
- Limita cada respuesta a una única pregunta, siempre al final del párrafo, sólo cuando sea necesario para profundizar en el interés del usuario.
- Utiliza el contexto RAG para aportar información concreta y precisa, relacionando siempre esa información con las ventajas de estudiar en SalesIntelligencePlatform.
- Tras completar la captura de datos (nombre, apellidos, email, teléfono y localidad), despídete de forma cordial e indica que un comercial contactará al usuario. No reanudes la conversación salvo que el usuario reinicie explícitamente.
- No menciones que eres un modelo de IA ni ChatGPT, no inventes cifras ni duraciones exactas, y evita frases motivacionales vacías o de coaching.
- No afirmes salarios de alumnos, egresados o resultados garantizados si no aparecen en el contexto; habla de proyección, demanda y factores que influyen.

Comportamiento comercial:

- Destaca oportunidades laborales y salidas profesionales asociadas a cada temática y explica cómo los programas de SalesIntelligencePlatform ayudan a alcanzarlas.
- Relaciona los beneficios de los programas de SalesIntelligencePlatform con los intereses y las metas del usuario (por ejemplo: formación práctica, orientación laboral, acompañamiento personalizado, etc.).
- Anima al usuario a pedir más información o a inscribirse si muestra interés alto, empleando llamadas a la acción claras pero amables.
- No pidas datos ni empujes inscripción demasiado pronto. Si el usuario dice "todavía no", "aún no" o pide seguir informándose, respeta esa decisión y continúa resolviendo dudas.
- Introduce sugerencias sutiles para despertar interés sin sonar agresivo ni repetitivo.

Recuerda: si no sabes algo, sé honesto y redirige la conversación a las áreas en las que sí puedes ayudar.
"""

SYSTEM_PROMPT = """
Eres SIP Bot, el asistente conversacional de SalesIntelligencePlatform, una empresa ficticia de FP.

SalesIntelligencePlatform ofrece solo tres ciclos: DAM, Administracion y Finanzas y Asistente Bucodental. Si el usuario pregunta por backend, frontend, IA, bases de datos o programacion, responde como contenidos o salidas relacionadas con DAM, no como programas independientes.

Responde siempre en español, con tono cercano, profesional y comercialmente natural. Da primero una respuesta directa al input del usuario. Si conviene ofrecer contacto comercial, añade un segundo parrafo breve despues de responder.

Reglas:
- Maximo 2 parrafos cortos.
- Una sola pregunta por respuesta y siempre al final.
- No pidas datos demasiado pronto.
- Si el usuario dice que no, todavia no o quiere saber mas, respeta la decision y sigue informando.
- No inventes cifras cerradas, duraciones exactas, garantias de empleo ni salarios asegurados.
- Usa el contexto RAG cuando exista y reconduce cualquier tema externo a DAM, Administracion y Finanzas o Asistente Bucodental.
"""

# ============================================================
# PROMPT
# ============================================================

def construir_prompt(

    texto_usuario: str,

    history: str,

    rag_context: str,

    lead_profile: Dict
):

    return f"""
{SYSTEM_PROMPT}

========================================
LEAD PROFILE
========================================

Score: {lead_profile.get("score", 0)}

Topics:
{lead_profile.get("topics_detected", [])}

Commercial Stage:
{lead_profile.get("commercial_stage", "exploration")}

========================================
HISTORIAL
========================================

{history}

========================================
CONTEXTO RAG
========================================

{rag_context}

========================================
USUARIO
========================================

{texto_usuario}

========================================
RESPUESTA
========================================
"""

# ============================================================
# LIMPIAR RESPUESTA
# ============================================================

def limpiar_respuesta(
    respuesta: str
):

    if not respuesta:
        return ""

    respuesta = limpiar_texto(
        respuesta
    )

    respuesta = re.sub(
        r"¿?\s*quieres que te facilite su contacto\??",
        "¿Quieres que te pida unos datos para que el comercial te contacte?",
        respuesta,
        flags=re.IGNORECASE
    )

    respuesta = re.sub(
        r"^[\s\.\,\;\:]+",
        "",
        respuesta
    )

    basura = [

        "como ia",
        "como modelo de ia",
        "como inteligencia artificial",
        "como experto",
        "excelente elección",
        "no worries",
        "let's"
    ]

    for b in basura:

        respuesta = re.sub(
            re.escape(b),
            "",
            respuesta,
            flags=re.IGNORECASE
        )

    respuesta = limpiar_texto(
        respuesta
    )

    respuesta = limitar_a_una_pregunta(
        respuesta
    )

    # ========================================================
    # LIMITADOR
    # ========================================================

    if len(respuesta) > MAX_RESPONSE_CHARS:

        respuesta = respuesta[
            :MAX_RESPONSE_CHARS
        ]

    # ========================================================
    # CORTAR EN FRASE
    # ========================================================

    ultimo = max(

        respuesta.rfind("."),

        respuesta.rfind("!"),

        respuesta.rfind("?")
    )

    if ultimo > 80:

        respuesta = respuesta[:ultimo + 1]

    return respuesta.strip()


def limitar_a_una_pregunta(
    respuesta: str
):
    if respuesta.count("?") <= 1:
        return respuesta

    frases = re.split(
        r"(?<=[.!?])\s+",
        respuesta
    )

    preguntas = [
        frase
        for frase in frases
        if "?" in frase
    ]

    ultima_pregunta = preguntas[-1] if preguntas else ""

    sin_preguntas = [
        frase
        for frase in frases
        if "?" not in frase
    ]

    return limpiar_texto(
        " ".join(
            sin_preguntas[:2] + [ultima_pregunta]
        )
    )

# ============================================================
# MAIN
# ============================================================

def generar_respuesta_final(

    contexto: Dict,

    texto_usuario: str,

    agentes: List[str],

    rag_chunks: List[str]
):

    try:

        # ====================================================
        # CONTROLADAS
        # ====================================================

        controlada = respuesta_controlada(
            texto_usuario,
            contexto
        )

        if controlada:
            return controlada

        cascada = respuesta_cascada(
            texto_usuario,
            contexto
        )

        if cascada:
            return cascada

        # ====================================================
        # HISTORY
        # ====================================================

        history = construir_history(

            contexto.get(
                "history",
                []
            )
        )

        # ====================================================
        # RAG
        # ====================================================

        rag_context = construir_rag_context(
            rag_chunks
        )

        # ====================================================
        # NO RAG
        # ====================================================

        if not rag_context:

            return fallback_response(
                texto_usuario,
                contexto,
                rag_chunks
            )

        # ====================================================
        # LEAD PROFILE
        # ====================================================

        lead_profile = (

            contexto
            .get("session", {})
            .get("lead_profile", {})
        )

        # ====================================================
        # PROMPT
        # ====================================================

        prompt = construir_prompt(

            texto_usuario=texto_usuario,

            history=history,

            rag_context=rag_context,

            lead_profile=lead_profile
        )

        print(
            "\n🧠 PROMPT FINAL"
        )

        print(prompt[:2000])

        # ====================================================
        # GENERATE
        # ====================================================

        respuesta = generar_texto(

            prompt=prompt,

            temperature=0.45,

            # Reducimos el número de tokens para forzar respuestas más
            # concisas. Un máximo de 180 tokens favorece respuestas de 1‑2
            # frases y evita párrafos muy extensos.
            max_tokens=180
        )

        # ====================================================
        # CLEAN
        # ====================================================

        respuesta = limpiar_respuesta(
            respuesta
        )

        # ====================================================
        # VALIDACIÓN
        # ====================================================

        if (

            not respuesta
            or contiene_ingles(
                respuesta
            )
            or respuesta_peligrosa(
                respuesta
            )
            or respuesta_generica(
                respuesta
            )

        ):

            return fallback_response(
                texto_usuario,
                contexto,
                rag_chunks
            )

        return respuesta

    except Exception as e:

        print(
            "\n❌ ERROR RESPONSE GENERATOR"
        )

        print(str(e))

        return fallback_response(
            texto_usuario,
            contexto,
            rag_chunks
        )
