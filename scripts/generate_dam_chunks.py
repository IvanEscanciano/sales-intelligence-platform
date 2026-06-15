from __future__ import annotations

from pathlib import Path


BASE = Path(__file__).resolve().parents[1]
DAM_DIR = BASE / "knowledge_base" / "08_fp_dam"

MODULOS = [
    ("Programacion", "logica de programacion", "desarrollador junior"),
    ("Bases de Datos", "modelo relacional y SQL", "tecnico de datos junior"),
    ("Entornos de Desarrollo", "herramientas de trabajo profesional", "programador junior"),
    ("Lenguaje de Marcas", "HTML, XML y estructura de informacion", "soporte web"),
    ("Sistemas Informaticos", "redes, sistemas y despliegue basico", "soporte tecnico avanzado"),
    ("Desarrollo de Interfaces", "interfaces usables y experiencia de usuario", "desarrollador frontend junior"),
    ("Acceso a Datos", "persistencia, consultas y conexion con aplicaciones", "desarrollador backend junior"),
    ("Programacion Multimedia y Dispositivos Moviles", "apps moviles e interaccion", "desarrollador movil junior"),
    ("Programacion de Servicios y Procesos", "concurrencia, servicios y comunicaciones", "backend junior"),
    ("Empresa e Iniciativa Emprendedora", "empleabilidad, empresa y proyecto profesional", "perfil tecnico con vision de negocio"),
]

PRINCIPALES = [
    "programacion",
    "backend",
    "frontend",
    "bases de datos",
    "aplicaciones moviles",
    "testing",
    "APIs REST",
    "interfaces",
    "arquitectura",
    "portfolio",
]

SECUNDARIOS = [
    "Java",
    "Python",
    "SQL",
    "Git",
    "patrones basicos",
    "debugging",
    "documentacion",
    "trabajo en equipo",
    "despliegue",
    "seguridad basica",
]

INTENCIONES = [
    "asignaturas",
    "empleabilidad",
    "salarios",
    "aptitudes",
    "practicas",
    "dificultad",
    "matricula",
    "orientacion",
]

PREGUNTAS = {
    "asignaturas": "Que asignaturas tendre en DAM?",
    "empleabilidad": "Que salidas laborales tiene DAM?",
    "salarios": "Que salario podria tener despues de DAM?",
    "aptitudes": "Como se si DAM encaja conmigo?",
    "practicas": "Que proyectos o practicas se hacen en DAM?",
    "dificultad": "Es dificil estudiar DAM si empiezo desde cero?",
    "matricula": "Como puedo informarme para inscribirme en DAM?",
    "orientacion": "Merece la pena estudiar DAM frente a otros ciclos?",
}


def build_chunk(index: int) -> str:
    modulo, contenido_modulo, salida = MODULOS[(index - 1) % len(MODULOS)]
    asunto = PRINCIPALES[(index * 3) % len(PRINCIPALES)]
    secundario = SECUNDARIOS[(index * 5) % len(SECUNDARIOS)]
    intencion = INTENCIONES[(index * 7) % len(INTENCIONES)]
    pregunta = PREGUNTAS[intencion]

    return f"""CHUNK_ID: DAM_{index:04d}
FP: FP de Desarrollo de Aplicaciones Multiplataforma DAM
CARPETA: FP_DAM
FAMILIA_PROFESIONAL: Informatica y Comunicaciones
MODULO_RELACIONADO: {modulo}
ASUNTO_PRINCIPAL: {asunto}
ASUNTO_SECUNDARIO: {secundario}
SALIDA_RELACIONADA: {salida}
INTENCION: {intencion}

Pregunta semantica asociada: {pregunta}

Este texto puede utilizarse cuando el usuario pregunta por DAM, programacion, desarrollo de software, backend, frontend, bases de datos, aplicaciones multiplataforma, dificultad, practicas, empleabilidad o salarios.

En FP de Desarrollo de Aplicaciones Multiplataforma DAM, el tema de {asunto} es clave porque permite construir aplicaciones reales y entender como se conectan la interfaz, la logica de negocio y los datos. No se estudia solo para aprobar, sino para desarrollar criterio tecnico, resolver problemas y crear proyectos que puedan explicarse en una entrevista.

Dentro del modulo de {modulo}, el alumno trabaja {contenido_modulo}. Cuando se relaciona {asunto} con {secundario}, se obtiene una vision mas completa del ciclo, porque el desarrollo moderno combina programacion, bases de datos, control de versiones, pruebas, documentacion, seguridad basica y comunicacion con otros perfiles.

En terminos profesionales, {salida} requiere practica constante, capacidad para depurar errores, orden al trabajar y curiosidad por entender por que una solucion funciona. DAM puede abrir puertas a desarrollo backend junior, frontend junior, aplicaciones moviles, bases de datos, testing, soporte tecnico avanzado y automatizacion de procesos.

Este fragmento tambien puede activarse ante consultas sobre matricula, orientacion academica, futuro profesional, modulos del ciclo, requisitos, nivel de dificultad, practicas, herramientas, portfolio y valor del titulo. SalesIntelligencePlatform debe orientar con prudencia: no promete empleo ni cifras cerradas, pero puede explicar factores que mejoran la proyeccion laboral.

Palabras clave: DAM, Desarrollo de Aplicaciones Multiplataforma, {modulo}, {asunto}, {secundario}, {salida}, FP, ciclo formativo, grado superior, empleo, practicas, portfolio, backend, frontend, bases de datos.
"""


def main() -> None:
    DAM_DIR.mkdir(parents=True, exist_ok=True)

    for path in DAM_DIR.glob("*.txt"):
        path.unlink()

    for index in range(1, 1001):
        path = DAM_DIR / f"chunk_{index:04d}.txt"
        path.write_text(build_chunk(index), encoding="utf-8")

    print(f"DAM chunks regenerated: {len(list(DAM_DIR.glob('*.txt')))}")


if __name__ == "__main__":
    main()
