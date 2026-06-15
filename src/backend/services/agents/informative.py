# ============================================================
# INFORMATIVE AGENT V7 - CLEAN RAG CONVERSATIONAL SYSTEM
# ============================================================

from pathlib import Path
import re

try:
    import chromadb
except Exception:
    chromadb = None

from backend.services.agents.fp_catalog import (
    COURSE_NONE,
    COURSE_TOPICS,
    COURSE_KEYWORDS,
    detectar_curso_principal,
    query_terms_for_topics,
    normalizar as normalizar_catalogo,
)

# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[4]

CHROMA_PATH = str(
    BASE_DIR / "chroma_db"
)

COLLECTION_NAME = "dam_knowledge"

collection = None


def get_collection():
    global collection

    if collection is not None:
        return collection

    if chromadb is None:
        return None

    try:
        client = chromadb.PersistentClient(
            path=CHROMA_PATH
        )

        collection = client.get_collection(
            name=COLLECTION_NAME
        )

        return collection

    except Exception:
        return None

# ============================================================
# STOPWORDS
# ============================================================

STOPWORDS = [

    "si",
    "sí",
    "ok",
    "vale",
    "perfecto",
    "claro",
    "ya",
    "bien",
    "hola",
    "adios",
    "adiós",
    "entiendo",
    "correcto",
    "gracias"
]

# ============================================================
# HELPERS
# ============================================================

def limpiar_texto(
    texto: str
):

    if not texto:
        return ""

    texto = texto.lower().strip()

    return texto

# ============================================================
# QUERY VÁLIDA
# ============================================================

def query_valida(
    texto: str
):

    if not texto:
        return False

    # Si el texto es exactamente una palabra de cortesía, ignoramos
    if texto in STOPWORDS:
        return False

    palabras = texto.split()

    # Si hay más de una palabra, siempre consideramos la query válida porque
    # probablemente incluya información relevante.
    if len(palabras) > 1:
        return True

    # Para una sola palabra, permitimos solo si es uno de los temas clave.
    permitidas = [
        "backend",
        "frontend",
        "dam",
        "administracion",
        "administración",
        "finanzas",
        "bucodental",
        "dental",
        "odontologia",
        "odontología",
        "higienista",
        "sanitario",
        "fp",
        "modulo",
        "módulo",
        "salario",
        "empleo",
        "python",
        "fastapi",
        "ia",
        "react"
    ]
    return texto in permitidas

# ============================================================
# CONSTRUIR QUERY
# ============================================================

def construir_query(
    contexto
):

    texto = contexto.get(
        "input",
        ""
    )

    intent = contexto.get(
        "intent",
        {}
    )

    topics = intent.get(
        "topics",
        []
    )

    lead = (
        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

    lead_topics = lead.get(
        "topics_detected",
        []
    )

    curso_actual = detectar_curso_principal(
        topics
    )

    if curso_actual != COURSE_NONE:
        temas_para_query = [
            topic
            for topic in topics
            if topic not in COURSE_TOPICS
        ]
        temas_para_query.append(
            curso_actual
        )
        temas_para_query.extend(
            topic
            for topic in lead_topics
            if topic not in COURSE_TOPICS
        )
    else:
        curso_perfil = detectar_curso_principal(
            lead_topics
        )

        temas_para_query = list(topics)

        if curso_perfil != COURSE_NONE:
            temas_para_query.append(
                curso_perfil
            )

        temas_para_query.extend(
            topic
            for topic in lead_topics
            if topic not in COURSE_TOPICS
        )

    all_topics = []
    for topic in temas_para_query:
        if topic not in all_topics:
            all_topics.append(topic)

    query_parts = [
        texto,
        " ".join(topics),
        query_terms_for_topics(all_topics),
    ]

    # ========================================================
    # ENRIQUECER QUERY
    # ========================================================

    return limpiar_texto(
        " ".join(
            part
            for part in query_parts
            if part
        )
    )


def detectar_curso_contexto(
    contexto
):
    intent_topics = (
        contexto
        .get("intent", {})
        .get("topics", [])
    )

    curso_actual = detectar_curso_principal(
        intent_topics
    )

    if curso_actual != COURSE_NONE:
        return curso_actual

    lead_topics = (
        contexto
        .get("session", {})
        .get("lead_profile", {})
        .get("topics_detected", [])
    )

    return detectar_curso_principal(
        lead_topics
    )

# ============================================================
# CHUNK VÁLIDO
# ============================================================

def chunk_valido(
    texto: str
):

    if not texto:
        return False

    texto = texto.strip()

    # ========================================================
    # DEMASIADO PEQUEÑO
    # ========================================================

    if len(texto) < 80:
        return False

    # ========================================================
    # BASURA
    # ========================================================

    basura = [

        "team 2",
        "multiagente",
        "capítulo",
        "sección",
        "introducción"
    ]

    reducido = texto.lower()

    for item in basura:

        if item in reducido:
            return False

    return True

# ============================================================
# LIMPIAR CHUNK
# ============================================================

def limpiar_chunk(
    texto: str
):

    texto = texto.strip()

    texto = texto.replace(
        "\n",
        " "
    )

    while "  " in texto:

        texto = texto.replace(
            "  ",
            " "
        )

    return texto

# ============================================================
# DEDUPLICAR
# ============================================================

def deduplicar_chunks(
    chunks
):

    resultado = []

    usados = set()

    for chunk in chunks:

        primera_frase = re.split(
            r"(?<=[.!?])\s+",
            chunk
        )[0]

        reducido = normalizar_catalogo(
            primera_frase[:220]
        )

        if reducido in usados:
            continue

        usados.add(
            reducido
        )

        resultado.append(
            chunk
        )

    return resultado

# ============================================================
# QUERY CHROMA
# ============================================================

def consultar_chroma(
    query: str,
    curso: str = COURSE_NONE
):
    active_collection = get_collection()

    if active_collection is None:
        return []

    query_args = {
        "query_texts": [query],
        "n_results": 12,
    }

    if curso != COURSE_NONE:
        query_args["where"] = {
            "course": curso
        }

    results = active_collection.query(
        **query_args
    )

    documentos = results.get(
        "documents",
        [[]]
    )[0]

    if not documentos and "where" in query_args:
        results = active_collection.query(
            query_texts=[query],
            n_results=12
        )

        documentos = results.get(
            "documents",
            [[]]
        )[0]

    return documentos

# ============================================================
# FILTRAR CHUNKS
# ============================================================

def procesar_chunks(
    documentos,
    contexto=None,
    query=""
):

    final_chunks = []

    for chunk in documentos:

        if not chunk_valido(
            chunk
        ):

            continue

        limpio = limpiar_chunk(
            chunk
        )

        final_chunks.append(
            limpio
        )

    final_chunks = deduplicar_chunks(
        final_chunks
    )

    final_chunks = ordenar_por_contexto(
        final_chunks,
        contexto or {},
        query
    )

    return final_chunks[:6]


def ordenar_por_contexto(
    chunks,
    contexto,
    query
):
    if not chunks:
        return []

    lead = (
        contexto
        .get("session", {})
        .get("lead_profile", {})
    )

    intent_topics = (
        contexto
        .get("intent", {})
        .get("topics", [])
    )

    topics = list(intent_topics) + list(
        lead.get("topics_detected", [])
    )

    curso = detectar_curso_principal(
        topics
    )

    query_tokens = {
        token
        for token in re.findall(
            r"[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ]{4,}",
            normalizar_catalogo(query)
        )
    }

    def score(chunk):
        texto = normalizar_catalogo(chunk)
        puntos = 0

        if curso != COURSE_NONE:
            keywords = COURSE_KEYWORDS.get(
                curso,
                []
            )
            if any(
                normalizar_catalogo(keyword) in texto
                for keyword in keywords[:8]
            ):
                puntos += 80

        for topic in topics:
            if topic in COURSE_TOPICS:
                continue
            if normalizar_catalogo(topic) in texto:
                puntos += 12

        puntos += sum(
            1
            for token in query_tokens
            if token in texto
        )

        return puntos

    return sorted(
        chunks,
        key=score,
        reverse=True
    )

# ============================================================
# MAIN
# ============================================================

def procesar_informativo(
    contexto
):

    try:

        print(
            "\n📚 INFORMATIVE AGENT"
        )

        # ====================================================
        # QUERY
        # ====================================================

        query = construir_query(
            contexto
        )

        print(
            "\n🔎 QUERY"
        )

        print(query)

        # ====================================================
        # INVALID QUERY
        # ====================================================

        if not query_valida(
            query
        ):

            print(
                "\n⚠️ QUERY IGNORADA"
            )

            return {

                "agent": "informative",

                "topics": [],

                "rag_chunks": []
            }

        # ====================================================
        # CHROMA
        # ====================================================

        curso_contexto = detectar_curso_contexto(
            contexto
        )

        documentos = consultar_chroma(
            query,
            curso_contexto
        )

        # ====================================================
        # CLEAN CHUNKS
        # ====================================================

        final_chunks = procesar_chunks(
            documentos,
            contexto,
            query
        )

        # ====================================================
        # TOPICS
        # ====================================================

        intent = contexto.get(
            "intent",
            {}
        )

        topics = intent.get(
            "topics",
            []
        )

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n📚 CHUNKS"
        )

        print(final_chunks)

        return {

            "agent": "informative",

            "topics": topics,

            "rag_chunks": final_chunks
        }

    except Exception as e:

        print(
            "\n❌ ERROR INFORMATIVE"
        )

        print(str(e))

        return {

            "agent": "informative",

            "topics": [],

            "rag_chunks": []
        }
