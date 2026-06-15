# ============================================================
# INFORMATIVE NODE V3 - STABLE INFORMATIVE NODE
# ============================================================

from backend.services.agents.informative import (
    procesar_informativo
)

# ============================================================
# MAIN
# ============================================================

def informative_node(state):

    try:

        print(
            "\n📚 NODE INFORMATIVE"
        )

        # ====================================================
        # INFORMATIVE AGENT
        # ====================================================

        result = procesar_informativo(
            state
        )

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n📊 INFORMATIVE RESULT"
        )

        print(result)

        # ====================================================
        # NO RESULT
        # ====================================================

        if not result:

            state["rag_chunks"] = []

            return state

        # ====================================================
        # RAG CHUNKS
        # ====================================================

        rag_chunks = result.get(
            "rag_chunks",
            []
        )

        # ====================================================
        # SAFE RAG
        # ====================================================

        if not rag_chunks:

            rag_chunks = []

        # ====================================================
        # SAVE RAG
        # ====================================================

        state["rag_chunks"] = rag_chunks

        # ====================================================
        # TOPICS
        # ====================================================

        topics = result.get(
            "topics",
            []
        )

        lead = (

            state
            .get("session", {})
            .get("lead_profile", {})
        )

        actuales = lead.get(
            "topics_detected",
            []
        )

        for topic in topics:

            if topic not in actuales:

                actuales.append(
                    topic
                )

        lead[
            "topics_detected"
        ] = actuales

        print(
            "\n✅ RAG CHUNKS GUARDADOS"
        )

        print(rag_chunks)

        return state

    except Exception as e:

        print(
            "\n❌ ERROR INFORMATIVE NODE"
        )

        print(str(e))

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        state["rag_chunks"] = []

        return state