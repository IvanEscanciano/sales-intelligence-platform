from __future__ import annotations

import re
import unicodedata


COURSE_DAM = "dam"
COURSE_ADMIN = "administracion_finanzas"
COURSE_BUCODENTAL = "asistente_bucodental"
COURSE_NONE = "sin_curso"

COURSE_TOPICS = [
    COURSE_DAM,
    COURSE_ADMIN,
    COURSE_BUCODENTAL,
]

COURSE_LABELS = {
    COURSE_DAM: "DAM",
    COURSE_ADMIN: "Administracion y Finanzas",
    COURSE_BUCODENTAL: "Asistente Bucodental",
    COURSE_NONE: "Sin curso",
}

COURSE_QUERY_TERMS = {
    COURSE_DAM: "DAM desarrollo aplicaciones multiplataforma programacion software backend frontend bases datos",
    COURSE_ADMIN: "Administracion y Finanzas contabilidad fiscalidad recursos humanos gestion documental empresa",
    COURSE_BUCODENTAL: "Asistente Bucodental clinica dental paciente instrumental higiene odontologia gabinete",
}

SUPPORT_QUERY_TERMS = {
    "empleabilidad": "salidas laborales empleo trabajo practicas empresas funciones profesionales",
    "salarios": "salario sueldo dinero cobrar proyeccion salarial factores experiencia ciudad empresa",
    "matricula": "matricula inscripcion precio financiacion comercial contacto modalidad",
}

SUBTOPIC_LABELS = {
    "asignaturas": "asignaturas",
    "salidas": "salidas laborales",
    "salarios": "salarios",
    "duracion": "duración",
    "precio": "precio",
    "acceso": "acceso",
    "practicas": "prácticas",
    "modalidad": "modalidad",
    "horarios": "horarios",
    "dificultad": "dificultad",
    "aptitudes": "aptitudes",
    "herramientas": "herramientas",
    "titulacion": "titulación",
    "financiacion": "financiación",
    "becas": "becas",
    "empleabilidad": "empleabilidad",
}

SUBTOPIC_KEYWORDS = {
    "asignaturas": [
        "asignatura",
        "asignaturas",
        "modulo",
        "modulos",
        "materia",
        "materias",
        "temario",
        "estudiar",
        "aprendere",
        "aprender",
    ],
    "salidas": [
        "salida",
        "salidas",
        "salidas laborales",
        "trabajo",
        "empleo",
        "laboral",
        "funciones",
        "puestos",
    ],
    "salarios": [
        "salario",
        "salarios",
        "sueldo",
        "sueldos",
        "cobrar",
        "ganar",
        "dinero",
        "euros",
    ],
    "duracion": [
        "duracion",
        "dura",
        "cuanto dura",
        "tiempo",
        "anos",
        "años",
        "meses",
    ],
    "precio": [
        "precio",
        "coste",
        "costo",
        "cuesta",
        "cuanto cuesta",
        "pagar",
        "importe",
    ],
    "acceso": [
        "acceso",
        "requisitos",
        "entrar",
        "necesito",
        "bachiller",
        "grado medio",
        "prueba de acceso",
    ],
    "practicas": [
        "practica",
        "practicas",
        "fct",
        "empresa",
        "empresas",
        "portfolio",
        "proyecto",
        "proyectos",
    ],
    "modalidad": [
        "modalidad",
        "online",
        "presencial",
        "distancia",
        "semipresencial",
        "remoto",
    ],
    "horarios": [
        "horario",
        "horarios",
        "mañana",
        "tarde",
        "turno",
        "clases",
    ],
    "dificultad": [
        "dificultad",
        "dificil",
        "difícil",
        "facil",
        "fácil",
        "complicado",
        "nivel",
    ],
    "aptitudes": [
        "aptitud",
        "aptitudes",
        "perfil",
        "encaja",
        "sirvo",
        "valgo",
        "habilidades",
        "cualidades",
    ],
    "herramientas": [
        "herramientas",
        "software",
        "programas",
        "tecnologias",
        "tecnologías",
        "material",
    ],
    "titulacion": [
        "titulo",
        "título",
        "titulacion",
        "titulación",
        "oficial",
        "grado superior",
        "certificado",
    ],
    "financiacion": [
        "financiacion",
        "financiación",
        "financiar",
        "plazos",
        "cuotas",
    ],
    "becas": [
        "beca",
        "becas",
        "ayuda",
        "ayudas",
        "subvencion",
        "subvención",
    ],
    "empleabilidad": [
        "empleabilidad",
        "demanda",
        "futuro",
        "contratar",
        "mercado laboral",
    ],
}

SUBTOPIC_QUERY_TERMS = {
    "asignaturas": "asignaturas modulos temario materias contenidos aprender",
    "salidas": "salidas laborales empleo trabajo funciones puestos empresas",
    "salarios": "salario sueldo cobrar dinero proyeccion experiencia ciudad empresa",
    "duracion": "duracion tiempo anos meses curso calendario horas",
    "precio": "precio coste cuotas matricula importe modalidad financiacion",
    "acceso": "acceso requisitos bachiller grado medio prueba acceso documentacion",
    "practicas": "practicas fct empresa tareas proyecto portfolio experiencia",
    "modalidad": "modalidad online presencial semipresencial distancia campus",
    "horarios": "horarios turno manana tarde clases compatibilidad",
    "dificultad": "dificultad nivel esfuerzo estudiar empezar desde cero",
    "aptitudes": "aptitudes perfil habilidades cualidades encaje personalidad",
    "herramientas": "herramientas software tecnologias material programas",
    "titulacion": "titulo oficial titulacion grado superior certificado",
    "financiacion": "financiacion cuotas plazos pago facilidades",
    "becas": "becas ayudas subvenciones requisitos solicitud",
    "empleabilidad": "empleabilidad demanda mercado laboral futuro contratacion",
}

MENU_SUBTOPICS = [
    "asignaturas",
    "salidas",
    "salarios",
    "duracion",
    "precio",
    "acceso",
    "practicas",
    "modalidad",
    "horarios",
    "dificultad",
    "aptitudes",
    "herramientas",
    "titulacion",
    "financiacion",
]

COURSE_KEYWORDS = {
    COURSE_DAM: [
        "dam",
        "desarrollo de aplicaciones multiplataforma",
        "aplicaciones multiplataforma",
        "programacion",
        "programación",
        "software",
        "desarrollo de software",
        "backend",
        "frontend",
        "bases de datos",
        "java",
        "python",
        "android",
        "app",
        "apps",
        "informatica",
        "informática",
    ],
    COURSE_ADMIN: [
        "administracion y finanzas",
        "administración y finanzas",
        "admnistracion y finanzas",
        "adminstracion y finanzas",
        "administracion",
        "administración",
        "admnistracion",
        "adminstracion",
        "finanzas",
        "contabilidad",
        "gestion administrativa",
        "gestión administrativa",
        "fiscalidad",
        "tesoreria",
        "tesorería",
        "recursos humanos",
        "ofimatica",
        "ofimática",
        "facturacion",
        "facturación",
        "nominas",
        "nóminas",
    ],
    COURSE_BUCODENTAL: [
        "asistente bucodental",
        "higiene bucodental",
        "higienista",
        "bucodental",
        "dental",
        "odontologia",
        "odontología",
        "clinica dental",
        "clínica dental",
        "gabinete dental",
        "salud bucodental",
        "sanitario",
        "sanitaria",
        "paciente dental",
        "auxiliar dental",
        "instrumental dental",
    ],
}

SUPPORT_TOPICS = {
    "empleabilidad": [
        "empleo",
        "trabajo",
        "empresa",
        "empresas",
        "salidas",
        "salidas laborales",
        "practicas",
        "prácticas",
        "contrato",
        "portfolio",
    ],
    "salarios": [
        "salario",
        "salarios",
        "sueldo",
        "sueldos",
        "euros",
        "dinero",
        "cobrar",
        "ganar",
    ],
    "matricula": [
        "matricula",
        "matrícula",
        "precio",
        "financiacion",
        "financiación",
        "apuntarme",
        "matricularme",
        "inscribirme",
        "inscripcion",
        "inscripción",
    ],
}


def normalizar(texto: str) -> str:
    if not texto:
        return ""

    texto = texto.strip().lower()
    texto = re.sub(r"\s+", " ", texto)
    texto = "".join(
        char
        for char in unicodedata.normalize("NFD", texto)
        if unicodedata.category(char) != "Mn"
    )
    return texto


def _contiene(texto: str, palabra: str) -> bool:
    return normalizar(palabra) in texto


def detectar_cursos(texto: str) -> list[str]:
    texto_norm = normalizar(texto)
    encontrados: list[str] = []

    for topic, keywords in COURSE_KEYWORDS.items():
        if any(_contiene(texto_norm, keyword) for keyword in keywords):
            encontrados.append(topic)

    return encontrados


def detectar_topics_formacion(texto: str) -> list[str]:
    texto_norm = normalizar(texto)
    encontrados = detectar_cursos(texto_norm)

    for topic, keywords in SUBTOPIC_KEYWORDS.items():
        if any(_contiene(texto_norm, keyword) for keyword in keywords):
            encontrados.append(topic)

    for topic, keywords in SUPPORT_TOPICS.items():
        if any(_contiene(texto_norm, keyword) for keyword in keywords):
            encontrados.append(topic)

    final: list[str] = []
    for topic in encontrados:
        if topic not in final:
            final.append(topic)

    return final


def detectar_curso_principal(topics: list[str] | None) -> str:
    topics = topics or []

    for topic in reversed(topics):
        if topic in COURSE_TOPICS:
            return topic

    return COURSE_NONE


def etiqueta_curso(topic: str | None) -> str:
    return COURSE_LABELS.get(topic or COURSE_NONE, COURSE_LABELS[COURSE_NONE])


def detectar_subtemas(texto: str) -> list[str]:
    texto_norm = normalizar(texto)
    encontrados: list[str] = []

    for topic, keywords in SUBTOPIC_KEYWORDS.items():
        if any(_contiene(texto_norm, keyword) for keyword in keywords):
            encontrados.append(topic)

    return encontrados


def detectar_subtema_principal(topics: list[str] | None) -> str | None:
    topics = topics or []

    for topic in reversed(topics):
        if topic in SUBTOPIC_LABELS:
            return topic

    return None


def etiqueta_subtema(topic: str | None) -> str:
    if not topic:
        return ""

    return SUBTOPIC_LABELS.get(topic, topic)


def opciones_subtemas_texto() -> str:
    labels = [
        SUBTOPIC_LABELS[topic]
        for topic in MENU_SUBTOPICS
    ]

    return ", ".join(labels[:-1]) + f" o {labels[-1]}"


def query_terms_for_topics(topics: list[str] | None) -> str:
    topics = topics or []
    parts: list[str] = []

    course = detectar_curso_principal(topics)
    if course != COURSE_NONE:
        parts.append(COURSE_QUERY_TERMS[course])

    for topic in topics:
        if topic in SUPPORT_QUERY_TERMS:
            parts.append(SUPPORT_QUERY_TERMS[topic])
        if topic in SUBTOPIC_QUERY_TERMS:
            parts.append(SUBTOPIC_QUERY_TERMS[topic])

    return " ".join(parts)
