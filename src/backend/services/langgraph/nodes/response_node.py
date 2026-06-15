# ============================================================
# RESPONSE NODE V4 - FORCE GROQ FINAL GENERATION
# ============================================================

from backend.services.ai.response_generator import (
    generar_respuesta_final
)

# ============================================================
# MAIN
# ============================================================

def response_node(state):

    try:

        print(
            "\n💬 NODE RESPONSE"
        )

        # ====================================================
        # EXISTING RESPONSE
        # ====================================================

        existing_response = state.get(
            "response",
            ""
        )

        data_state = state.get(
            "data_state",
            {}
        )

        data_response = state.get(
            "data_response",
            {}
        )

        if (
            existing_response
            and (
                data_response.get("message")
                or data_state.get("active")
                or data_state.get("finished")
            )
        ):

            print(
                "\n✅ RESPONSE DATA PRESERVADA"
            )

            print(existing_response)

            return state

        # ====================================================
        # DEBUG
        # ====================================================

        if existing_response:

            print(
                "\n♻️ REFORMULANDO RESPONSE CON GROQ"
            )

            print(existing_response)

        # ====================================================
        # AGENTS
        # ====================================================

        agents = state.get(
            "agents",
            []
        )

        # ====================================================
        # RAG
        # ====================================================

        rag_chunks = state.get(
            "rag_chunks",
            []
        )

        # ====================================================
        # USER INPUT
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
        # BASE CONTEXT
        # ====================================================

        contexto_base = ""

        if existing_response:

            contexto_base += (
                f"\nRESPUESTA BASE:\n"
                f"{existing_response}\n"
            )

        # ====================================================
        # AGENT OUTPUTS
        # ====================================================

        agent_outputs = state.get(
            "agent_outputs",
            []
        )

        if agent_outputs:

            contexto_base += (
                "\nDATOS AGENTES:\n"
            )

            for output in agent_outputs:

                contexto_base += (
                    f"- {output}\n"
                )

        # ====================================================
        # GENERATE
        # ====================================================

        response = generar_respuesta_final(

            contexto={

                **state,

                "history": history,

                "base_response": contexto_base
            },

            texto_usuario=texto_usuario,

            agentes=agents,

            rag_chunks=rag_chunks
        )

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        if not response:

            response = existing_response

        # ====================================================
        # FINAL FALLBACK
        # ====================================================

        if not response:

            response = (
                "No tengo información concreta "
                "sobre eso ahora mismo 😊"
            )

        # ====================================================
        # SAVE RESPONSE
        # ====================================================

        state["response"] = response

        # ====================================================
        # DEBUG
        # ====================================================

        print(
            "\n✅ RESPONSE FINAL"
        )

        print(response)

        return state

    except Exception as e:

        print(
            "\n❌ ERROR RESPONSE NODE"
        )

        print(str(e))

        # ====================================================
        # SAFE FALLBACK
        # ====================================================

        if not state.get("response"):

            state["response"] = (

                "Ahora mismo estoy teniendo "
                "un pequeño problema técnico 😅"
            )

        return state
