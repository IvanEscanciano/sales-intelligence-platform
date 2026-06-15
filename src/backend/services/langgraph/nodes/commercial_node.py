# ============================================================
# COMMERCIAL NODE V3 - STABLE COMMERCIAL NODE
# ============================================================

from backend.services.agents.commercial import (
    procesar_comercial
)

# ============================================================
# MAIN
# ============================================================

def commercial_node(state):

    try:

        print(
            "\n💼 NODE COMMERCIAL"
        )

        # ====================================================
        # COMMERCIAL AGENT
        # ====================================================

        result = procesar_comercial(
            state
        )

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n📊 COMMERCIAL RESULT"
        )

        print(result)

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        if not result:

            state["commercial_data"] = {}

            return state

        # ====================================================
        # SAVE RESULT
        # ====================================================

        state["commercial_data"] = result

        # ====================================================
        # SESSION
        # ====================================================

        session = state.get(
            "session",
            {}
        )

        lead = session.get(
            "lead_profile",
            {}
        )

        # ====================================================
        # SCORE
        # ====================================================

        if result.get("score") is not None:

            lead["score"] = result.get(
                "score"
            )

        # ====================================================
        # STAGE
        # ====================================================

        if result.get("stage"):

            lead[
                "commercial_stage"
            ] = result.get(
                "stage"
            )

        # ====================================================
        # TOPICS
        # ====================================================

        nuevos_topics = result.get(
            "topics",
            []
        )

        actuales = lead.get(
            "topics_detected",
            []
        )

        for topic in nuevos_topics:

            if topic not in actuales:

                actuales.append(
                    topic
                )

        lead[
            "topics_detected"
        ] = actuales

        # ====================================================
        # HOOK
        # ====================================================

        hook = result.get(
            "hook"
        )

        # ====================================================
        # SAVE HOOK
        # ====================================================

        if hook:

            memory = lead.get(
                "conversation_memory",
                {}
            )

            memory[
                "last_commercial_hook"
            ] = hook

            lead[
                "conversation_memory"
            ] = memory

        # ====================================================
        # SAVE SESSION
        # ====================================================

        session["lead_profile"] = lead

        state["session"] = session

        print(
            "\n✅ COMMERCIAL ACTUALIZADO"
        )

        print({

            "score": lead.get("score"),

            "stage": lead.get(
                "commercial_stage"
            ),

            "topics": lead.get(
                "topics_detected"
            ),

            "hook": hook
        })

        return state

    except Exception as e:

        print(
            "\n❌ ERROR COMMERCIAL NODE"
        )

        print(str(e))

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        state["commercial_data"] = {}

        return state