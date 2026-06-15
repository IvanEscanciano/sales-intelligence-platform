# ============================================================
# QUALIFICATION NODE V3 - STABLE QUALIFICATION NODE
# ============================================================

from backend.services.agents.qualification import (
    procesar_qualification
)

# ============================================================
# MAIN
# ============================================================

def qualification_node(state):

    try:

        print(
            "\n📊 NODE QUALIFICATION"
        )

        # ====================================================
        # QUALIFICATION AGENT
        # ====================================================

        result = procesar_qualification(
            state
        )

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n📈 QUALIFICATION RESULT"
        )

        print(result)

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        if not result:

            state["qualification_data"] = {}

            return state

        # ====================================================
        # SAVE RESULT
        # ====================================================

        state["qualification_data"] = result

        # ====================================================
        # LEAD PROFILE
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
        # LEAD LEVEL
        # ====================================================

        if result.get("lead_level"):

            lead["lead_level"] = result.get(
                "lead_level"
            )

        # ====================================================
        # ENGAGEMENT
        # ====================================================

        if result.get("engagement"):

            lead["engagement_level"] = result.get(
                "engagement"
            )

        # ====================================================
        # URGENCY
        # ====================================================

        if result.get("urgency"):

            lead[
                "commercial_urgency"
            ] = result.get(
                "urgency"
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
        # SAVE SESSION
        # ====================================================

        session["lead_profile"] = lead

        state["session"] = session

        print(
            "\n✅ QUALIFICATION ACTUALIZADA"
        )

        print({

            "score": lead.get("score"),

            "lead_level": lead.get(
                "lead_level"
            ),

            "topics": lead.get(
                "topics_detected"
            )
        })

        return state

    except Exception as e:

        print(
            "\n❌ ERROR QUALIFICATION NODE"
        )

        print(str(e))

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        state["qualification_data"] = {}

        return state