# ============================================================
# DATA NODE V3 - STABLE DATA FLOW NODE
# ============================================================

from backend.services.agents.data import (
    procesar_datos
)

# ============================================================
# MAIN
# ============================================================

def data_node(state):

    try:

        print(
            "\n📥 NODE DATA"
        )

        # ====================================================
        # DATA AGENT
        # ====================================================

        result = procesar_datos(
            state
        )

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n📊 DATA RESULT"
        )

        print(result)

        # ====================================================
        # NO RESULT
        # ====================================================

        if not result:

            return state

        # ====================================================
        # MESSAGE
        # ====================================================

        message = result.get(
            "message"
        )

        # ====================================================
        # FORCE START
        # ====================================================

        if result.get(
            "force_start"
        ):

            print(
                "\n🚀 DATA FLOW RESTART"
            )

        # ====================================================
        # SAVE RESPONSE
        # ====================================================

        if message:

            state["response"] = message

            print(
                "\n💬 DATA RESPONSE"
            )

            print(message)

        # ====================================================
        # DATA STATE
        # ====================================================

        if "data_state" not in state:

            state["data_state"] = {}

        # ====================================================
        # USER PROFILE
        # ====================================================

        session = state.get(
            "session",
            {}
        )

        if "user_profile" not in session:

            session["user_profile"] = {}

        state["session"] = session

        return state

    except Exception as e:

        print(
            "\n❌ ERROR DATA NODE"
        )

        print(str(e))

        return state