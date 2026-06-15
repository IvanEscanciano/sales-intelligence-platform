# ============================================================
# INTENT NODE V3 - STABLE INTENT NODE
# ============================================================

from backend.services.ai.intent_classifier import (
    clasificar_intencion_ia
)

# ============================================================
# MAIN
# ============================================================

def intent_node(state):

    try:

        print(
            "\n🧠 NODE INTENT"
        )

        # ====================================================
        # INPUT
        # ====================================================

        texto_usuario = state.get(
            "input",
            ""
        )

        # ====================================================
        # HISTORY
        # ====================================================

        history = state.get(
            "history",
            []
        )

        # ====================================================
        # PREVIOUS CONTEXT
        # ====================================================

        contexto_previo = ""

        if history:

            ultimo = history[-1]

            contexto_previo = ultimo.get(
                "content",
                ""
            )

        # ====================================================
        # CLASSIFIER
        # ====================================================

        intent = clasificar_intencion_ia(

            texto_usuario,

            contexto_previo
        )

        # ====================================================
        # FALLBACK
        # ====================================================

        if not intent:

            intent = {

                "tipo": "general",

                "topic": "general",

                "topics": [],

                "exploration": True,

                "confidence": 0.40
            }

        # ====================================================
        # SAVE
        # ====================================================

        state["intent"] = intent

        print(
            "\n📊 INTENT DETECTADA"
        )

        print(intent)

        return state

    except Exception as e:

        print(
            "\n❌ ERROR INTENT NODE"
        )

        print(str(e))

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        state["intent"] = {

            "tipo": "general",

            "topic": "general",

            "topics": [],

            "exploration": True,

            "confidence": 0.30
        }

        return state