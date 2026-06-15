# ============================================================
# GRAPH ROUTER V5 - STABLE CONVERSATIONAL ROUTING
# ============================================================

# ============================================================
# SMALL TALK
# ============================================================

SMALL_TALK = [

    "hola",
    "buenas",
    "ok",
    # Eliminamos «vale» de la lista de small talk para tratarlo como una
    # confirmación que requiere una respuesta más contextual en lugar de un
    # simple saludo.
    "perfecto",
    "entiendo",
    "claro",
    "bien",
    "genial",
    "guay",
    "exacto",
    "correcto",
    "gracias",
    "okey"
    ,
    # Added variations to capture common typos and composite greetings
    "holas",
    "vale gracias",
    # Additional polite acknowledgements and combinations
    "vale, gracias",
    "okey, gracias",
    "okey gracias",
    "muchas gracias",
    "gracias!",
    "vale!",
    "vale ok"
    ,
    # Reconoce respuestas negativas cortas como parte del smalltalk.
    "no",
    "no gracias",
    "no, gracias"
    ,
    # Respuestas afirmativas breves como «si» y «sí» se gestionan como
    # follow‑ups (ver lista FOLLOWUPS) para que el asistente pueda
    # responder adecuadamente a preguntas previas. Por tanto, no las
    # incluimos en SMALL_TALK.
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
    # Respuestas breves que indican aceptación o continuidad. Tratarlas
    # como follow‑ups permite que el router envíe la solicitud al
    # procesador adecuado en vez de interpretarlas como small talk.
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

NEGATIVE_MESSAGES = [

    "que coño dices",
    "que dices",
    "no tiene sentido",
    "eres tonto",
    "estas tonto",
    "no entiendes",
    "wtf",
    "loco",
    "que mierda"
]

# ============================================================
# INFORMATIVE TOPICS
# ============================================================

INFORMATIVE_TOPICS = [

    "backend",
    "frontend",
    "empleabilidad",
    "salarios",
    "dam",
    "ia"
]

# ============================================================
# HELPERS
# ============================================================

def registrar_agente(
    state,
    agente
):

    actuales = state.get(
        "agents",
        []
    )

    if agente not in actuales:

        actuales.append(
            agente
        )

    state["agents"] = actuales

# ============================================================
# HELPERS
# ============================================================

def obtener_input(
    state
):

    texto = state.get(
        "input",
        ""
    )

    return texto.lower().strip()

# ============================================================
# HELPERS
# ============================================================

def obtener_score(
    state
):

    try:

        lead = (

            state
            .get("session", {})
            .get("lead_profile", {})
        )

        return lead.get(
            "score",
            0
        )

    except Exception:

        return 0

# ============================================================
# HELPERS
# ============================================================

def captura_datos_activa(
    state
):

    data_state = state.get(
        "data_state",
        {}
    )

    return (
        data_state.get("active")
        and not data_state.get("finished")
    )

# ============================================================
# HELPERS
# ============================================================

def es_smalltalk(
    texto
):
    """
    Determine if the message should be treated as small talk. We no longer
    rely solely on exact string matches; if any word in the input matches a
    known small talk token or the whole message matches, it is classified as
    small talk. This allows for phrases like "vale gracias" or "holas" to be
    captured.
    """
    if not texto:
        return False
    texto = texto.strip().lower()
    tokens = [t.strip() for t in texto.split()]
    cleaned_tokens = [
        t.strip(".,!?¡¿") for t in tokens
    ]
    # Consider it small talk only if all tokens are in SMALL_TALK and
    # the message is short (<=3 tokens). This prevents classifying
    # compound requests like "vale, hablame de backend" as small talk.
    if cleaned_tokens and len(cleaned_tokens) <= 3:
        return all(token in SMALL_TALK for token in cleaned_tokens)
    return False

# ============================================================
# HELPERS
# ============================================================

def es_followup(
    texto
):
    """
    Return True if the message is considered a follow‑up. This checks
    individual words within the message instead of requiring an exact string
    match so that messages like "y entonces" or "si claro" are recognised.
    """
    if not texto:
        return False
    texto = texto.strip().lower()
    if texto in FOLLOWUPS:
        return True
    tokens = [t.strip() for t in texto.split()]
    cleaned_tokens = [
        t.strip(".,!?¡¿") for t in tokens
    ]
    return any(token in FOLLOWUPS for token in cleaned_tokens)

# ============================================================
# HELPERS
# ============================================================

def es_negativo(
    texto
):

    for item in NEGATIVE_MESSAGES:

        if item in texto:
            return True

    return False

# ============================================================
# HELPERS
# ============================================================

def es_tecnologia(
    topic
):

    return topic in INFORMATIVE_TOPICS

# ============================================================
# INTENT ROUTE
# ============================================================

def route_after_intent(
    state
):

    try:

        registrar_agente(
            state,
            "intent"
        )

        texto = obtener_input(
            state
        )

        intent = state.get(
            "intent",
            {}
        )

        tipo = intent.get(
            "tipo",
            "general"
        )

        topic = intent.get(
            "topic",
            "general"
        )

        print(
            f"\n🧭 ROUTER TIPO: {tipo}"
        )

        print(
            f"🧭 ROUTER TOPIC: {topic}"
        )

        # ====================================================
        # DATA CAPTURE IN PROGRESS
        # ====================================================

        if captura_datos_activa(state):

            print(
                "\n📥 ROUTER → DATA (CAPTURA ACTIVA)"
            )

            return "data"

        # ====================================================
        # NEGATIVE
        # ====================================================

        if es_negativo(texto):

            print(
                "\n⚠️ ROUTER → RESPONSE (NEGATIVE)"
            )

            return "response"

        # ====================================================
        # SMALLTALK
        # ====================================================

        if es_smalltalk(texto):

            print(
                "\n💬 ROUTER → RESPONSE (SMALLTALK)"
            )

            return "response"

        # ====================================================
        # FOLLOWUP
        # ====================================================

        if es_followup(texto):

            print(
                "\n💬 ROUTER → RESPONSE (FOLLOWUP)"
            )

            return "response"

        # ====================================================
        # TECHNOLOGY
        # ====================================================

        if tipo == "technology":

            print(
                "\n📚 ROUTER → INFORMATIVE"
            )

            return "informative"

        # ====================================================
        # QUESTIONS
        # ====================================================

        if tipo == "question":

            print(
                "\n📚 ROUTER → INFORMATIVE (QUESTION)"
            )

            return "informative"

        # ====================================================
        # EXPLORATION
        # ====================================================

        if tipo == "exploration":

            print(
                "\n📚 ROUTER → INFORMATIVE (EXPLORATION)"
            )

            return "informative"

        # ====================================================
        # GENERAL TECH
        # ====================================================

        if es_tecnologia(topic):

            print(
                "\n📚 ROUTER → INFORMATIVE (TOPIC)"
            )

            return "informative"

        # ====================================================
        # DEFAULT
        # ====================================================

        print(
            "\n💬 ROUTER → RESPONSE (DEFAULT)"
        )

        return "response"

    except Exception as e:

        print(
            "\n❌ ERROR ROUTE INTENT"
        )

        print(str(e))

        return "response"

# ============================================================
# INFORMATIVE ROUTE
# ============================================================

def route_after_informative(
    state
):

    try:

        registrar_agente(
            state,
            "informative"
        )

        rag_chunks = state.get(
            "rag_chunks",
            []
        )

        # ====================================================
        # NO RAG
        # ====================================================

        if not rag_chunks:

            print(
                "\n💬 SIN RAG → RESPONSE"
            )

            return "response"

        print(
            "\n📊 ROUTER → QUALIFICATION"
        )

        return "qualification"

    except Exception as e:

        print(
            "\n❌ ERROR ROUTE INFORMATIVE"
        )

        print(str(e))

        return "response"

# ============================================================
# QUALIFICATION ROUTE
# ============================================================

def route_after_qualification(
    state
):

    try:

        registrar_agente(
            state,
            "qualification"
        )

        score = obtener_score(
            state
        )

        print(
            f"\n📊 SCORE ACTUAL: {score}"
        )

        # ====================================================
        # HOT LEAD
        # ====================================================

        if score >= 20:

            print(
                "\n💼 ROUTER → COMMERCIAL"
            )

            return "commercial"

        # ====================================================
        # LOW SCORE
        # ====================================================

        print(
            "\n💬 ROUTER → RESPONSE"
        )

        return "response"

    except Exception as e:

        print(
            "\n❌ ERROR ROUTE QUALIFICATION"
        )

        print(str(e))

        return "response"

# ============================================================
# COMMERCIAL ROUTE
# ============================================================

def route_after_commercial(
    state
):

    try:

        registrar_agente(
            state,
            "commercial"
        )

        session = state.get(
            "session",
            {}
        )

        user = session.get(
            "user_profile",
            {}
        )

        # ====================================================
        # USER IDENTIFIED
        # ====================================================

        if user.get("email"):

            print(
                "\n💬 ROUTER → RESPONSE"
            )

            return "response"

        # ====================================================
        # NEED DATA
        # ====================================================

        print(
            "\n📥 ROUTER → DATA"
        )

        return "data"

    except Exception as e:

        print(
            "\n❌ ERROR ROUTE COMMERCIAL"
        )

        print(str(e))

        return "response"

# ============================================================
# DATA ROUTE
# ============================================================

def route_after_data(
    state
):

    try:

        registrar_agente(
            state,
            "data"
        )

        print(
            "\n💬 ROUTER → RESPONSE"
        )

        return "response"

    except Exception as e:

        print(
            "\n❌ ERROR ROUTE DATA"
        )

        print(str(e))

        return "response"

# ============================================================
# FALLBACK
# ============================================================

def fallback_route(
    state
):

    print(
        "\n⚠️ FALLBACK ROUTE"
    )

    return "response"
