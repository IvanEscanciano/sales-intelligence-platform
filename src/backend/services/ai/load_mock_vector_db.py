# ============================================================
# LOAD MOCK VECTOR DB V12 - STABLE CLEAN RAG INGESTION
# ============================================================

import chromadb
from pathlib import Path
import uuid
import re

# ============================================================
# CONFIG
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[4]

CHROMA_PATH = str(
    BASE_DIR / "chroma_db"
)

COLLECTION_NAME = "dam_knowledge"

KNOWLEDGE_PATH = str(
    BASE_DIR / "knowledge_base"
)

CHUNK_SIZE = 700

CHUNK_OVERLAP_SENTENCES = 1

BATCH_SIZE = 128

VERBOSE = False

ENABLE_GLOBAL_DEDUP = False

# ============================================================
# CHROMADB CLIENT
# ============================================================

client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

# ============================================================
# RESET COLLECTION
# ============================================================

try:

    client.delete_collection(
        name=COLLECTION_NAME
    )

    print(
        "\n🗑️ Colección anterior eliminada"
    )

except Exception:

    pass

# ============================================================
# CREATE COLLECTION
# ============================================================

collection = client.get_or_create_collection(
    name=COLLECTION_NAME
)

# ============================================================
# HELPERS
# ============================================================

def limpiar_texto(
    texto: str
) -> str:

    if not texto:
        return ""

    texto = texto.strip()

    texto = re.sub(
        r"\s+",
        " ",
        texto
    )

    return texto


LINE_PREFIXES_TO_SKIP = (
    "CHUNK_ID:",
    "FP:",
    "CARPETA:",
    "FAMILIA_PROFESIONAL:",
    "MODULO_RELACIONADO:",
    "ASUNTO_PRINCIPAL:",
    "ASUNTO_SECUNDARIO:",
    "SALIDA_RELACIONADA:",
    "INTENCION:",
    "Pregunta semantica asociada:",
    "Pregunta semántica asociada:",
    "Este texto puede utilizarse",
    "Este fragmento tambien puede activarse",
    "Este fragmento también puede activarse",
    "Palabras clave:",
)


def preparar_contenido_rag(
    texto: str
) -> str:

    lineas_utiles = []

    for linea in texto.splitlines():

        linea = linea.strip()

        if not linea:
            continue

        if any(
            linea.startswith(prefijo)
            for prefijo in LINE_PREFIXES_TO_SKIP
        ):
            continue

        lineas_utiles.append(
            linea
        )

    return limpiar_texto(
        " ".join(
            lineas_utiles
        )
    )


def detectar_curso_source(
    source: str
) -> str:

    source = source.replace(
        "\\",
        "/"
    ).lower()

    if source.startswith("08_fp_dam/"):
        return "dam"

    if source.startswith("09_fp_administracion_finanzas/"):
        return "administracion_finanzas"

    if source.startswith("10_fp_asistente_bucodental/"):
        return "asistente_bucodental"

    return "general"

# ============================================================
# CHUNKER
# ============================================================

def dividir_chunks(

    texto: str,

    chunk_size: int = CHUNK_SIZE,

    overlap_sentences: int = CHUNK_OVERLAP_SENTENCES
):

    texto = limpiar_texto(
        texto
    )

    if not texto:
        return []

    frases = [
        limpiar_texto(frase)
        for frase in re.split(
            r"(?<=[.!?])\s+",
            texto
        )
        if limpiar_texto(frase)
    ]

    chunks = []
    actual = []

    def flush_actual():
        if not actual:
            return

        chunk = limpiar_texto(
            " ".join(
                actual
            )
        )

        if len(chunk) >= 60:
            chunks.append(
                chunk
            )

    def cortar_frase_larga(frase):
        palabras = frase.split()
        partes = []
        parte = []

        for palabra in palabras:
            candidato = limpiar_texto(
                " ".join(
                    parte + [palabra]
                )
            )

            if parte and len(candidato) > chunk_size:
                partes.append(
                    limpiar_texto(
                        " ".join(
                            parte
                        )
                    )
                )
                parte = [palabra]
            else:
                parte.append(
                    palabra
                )

        if parte:
            partes.append(
                limpiar_texto(
                    " ".join(
                        parte
                    )
                )
            )

        return partes

    for frase in frases:

        if len(frase) > chunk_size:
            flush_actual()
            actual = []

            chunks.extend(
                parte
                for parte in cortar_frase_larga(frase)
                if len(parte) >= 60
            )
            continue

        candidato = limpiar_texto(
            " ".join(
                actual + [frase]
            )
        )

        if actual and len(candidato) > chunk_size:
            flush_actual()
            actual = (
                actual[-overlap_sentences:]
                if overlap_sentences > 0
                else []
            )

        actual.append(
            frase
        )

    flush_actual()

    return chunks

# ============================================================
# CARGAR TXT
# ============================================================

def cargar_documentos():

    knowledge_dir = Path(
        KNOWLEDGE_PATH
    )

    if not knowledge_dir.exists():

        raise Exception(
            f"\n❌ No existe la carpeta: {KNOWLEDGE_PATH}"
        )

    archivos = list(
        knowledge_dir.rglob("*.txt")
    )

    if not archivos:

        raise Exception(
            "\n❌ No hay archivos TXT en knowledge_base"
        )

    documentos = []

    for archivo in archivos:

        try:

            contenido = archivo.read_text(
                encoding="utf-8"
            )

            contenido = preparar_contenido_rag(
                contenido
            )

            if not contenido:
                continue

            source = str(
                archivo.relative_to(
                    knowledge_dir
                )
            )

            documentos.append({

                "filename": archivo.name,
                "source": source,
                "course": detectar_curso_source(
                    source
                ),

                "content": contenido
            })

            if VERBOSE:
                print(
                    f"📄 Documento cargado: {archivo.name}"
                )

        except Exception as e:

            print(
                f"\n❌ Error leyendo {archivo.name}"
            )

            print(str(e))

    return documentos

# ============================================================
# DEDUPLICAR
# ============================================================

def chunk_duplicado(
    chunk: str,
    hashes: set
):

    reducido = limpiar_texto(
        chunk
    ).lower()

    if reducido in hashes:
        return True

    hashes.add(
        reducido
    )

    return False

# ============================================================
# INSERTAR DOCUMENTOS
# ============================================================

def insertar_documentos(
    documentos
):

    total_chunks = 0

    hashes_globales = set()

    batch_ids = []
    batch_docs = []
    batch_meta = []

    def flush_batch():
        nonlocal total_chunks

        if not batch_ids:
            return

        collection.add(
            ids=list(batch_ids),
            documents=list(batch_docs),
            metadatas=list(batch_meta)
        )

        total_chunks += len(
            batch_ids
        )

        batch_ids.clear()
        batch_docs.clear()
        batch_meta.clear()

    for doc in documentos:

        filename = doc["filename"]
        source = doc.get(
            "source",
            filename
        )
        course = doc.get(
            "course",
            "general"
        )

        contenido = doc["content"]

        chunks = dividir_chunks(
            contenido
        )

        if VERBOSE:
            print(
                f"\n🧠 Chunking {filename}"
            )

            print(
                f"➡️ {len(chunks)} chunks generados"
            )

        for i, chunk in enumerate(chunks):

            # =================================================
            # DUPLICADOS
            # =================================================

            if ENABLE_GLOBAL_DEDUP and chunk_duplicado(
                chunk,
                hashes_globales
            ):

                continue

            chunk_id = str(
                uuid.uuid4()
            )

            metadata = {

                "source": source,
                "course": course,

                "chunk": i,

                "length": len(chunk)
            }

            try:

                batch_ids.append(
                    chunk_id
                )

                batch_docs.append(
                    chunk
                )

                batch_meta.append(
                    metadata
                )

                if len(batch_ids) >= BATCH_SIZE:
                    flush_batch()

            except Exception as e:

                print(
                    f"\n❌ Error insertando chunk"
                )

                print(str(e))

    flush_batch()

    return total_chunks

# ============================================================
# VERIFY SEARCH
# ============================================================

def verificar_busqueda():

    try:

        resultado = collection.query(

            query_texts=[
                "backend python empleo dam"
            ],

            n_results=3
        )

        print(
            "\n🔍 TEST QUERY OK"
        )

        print(resultado)

    except Exception as e:

        print(
            "\n❌ ERROR TEST QUERY"
        )

        print(str(e))

# ============================================================
# MAIN
# ============================================================

print(
    "\n==================================="
)

print(
    "🚀 INICIANDO VECTOR DB"
)

print(
    "==================================="
)

# ============================================================
# LOAD DOCS
# ============================================================

documentos = cargar_documentos()

print(
    f"\n📚 Documentos encontrados: {len(documentos)}"
)

# ============================================================
# INSERT
# ============================================================

total_chunks = insertar_documentos(
    documentos
)

# ============================================================
# VERIFY
# ============================================================

total_final = collection.count()

verificar_busqueda()

# ============================================================
# FINAL
# ============================================================

print(
    "\n==================================="
)

print(
    "✅ VECTOR DB GENERADA"
)

print(
    "==================================="
)

print(
    f"\n📄 Documentos procesados: {len(documentos)}"
)

print(
    f"🧠 Chunks generados: {total_chunks}"
)

print(
    f"💾 Registros en ChromaDB: {total_final}"
)

print(
    "\n✅ Knowledge Base cargada correctamente"
)
