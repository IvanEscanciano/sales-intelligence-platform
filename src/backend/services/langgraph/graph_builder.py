# ============================================================
# GRAPH BUILDER V10 - CLEAN MULTIAGENT FLOW
# ============================================================

from langgraph.graph import StateGraph
from typing import TypedDict, Dict, List

# ============================================================
# AGENTS
# ============================================================

from backend.services.ai.intent_classifier import (
    clasificar_intencion_ia
)

from backend.services.agents.qualification import (
    procesar_qualification
)

from backend.services.agents.commercial import (
    procesar_comercial
)

from backend.services.agents.data import (
    procesar_datos
)

from backend.services.agents.informative import (
    procesar_informativo
)

# ============================================================
# RESPONSE GENERATOR
# ============================================================

from backend.services.ai.response_generator import (
    generar_respuesta_final
)

# ============================================================
# STATE
# ============================================================

class GraphState(
    TypedDict):

    input: str

    response: str

    session: Dict

    history: List

    active_agents: List

    data_state: Dict

    rag_chunks: List

    intent: Dict

# ============================================================
# INTENT NODE
# ============================================================

def intent_node(
    state: GraphState
):

    intent = clasificar_intencion_ia(

        state.get(
            "input",
            ""
        )
    )

    state["intent"] = intent

    state.setdefault("active_agents", []).append(
        "intent_classifier"
    )

    return state

# ============================================================
# QUALIFICATION NODE
# ============================================================

def qualification_node(
    state: GraphState
):

    qualification = procesar_qualification(
        state
    )

    state["qualification"] = qualification

    state.setdefault("active_agents", []).append(
        "qualification"
    )

    return state

# ============================================================
# COMMERCIAL NODE
# ============================================================

def commercial_node(
    state: GraphState
):

    commercial = procesar_comercial(
        state
    )

    state["commercial"] = commercial

    state.setdefault("active_agents", []).append(
        "commercial"
    )

    return state

# ============================================================
# DATA NODE
# ============================================================

def data_node(
    state: GraphState
):

    data_response = procesar_datos(
        state
    )

    state["data_response"] = data_response

    state.setdefault("active_agents", []).append(
        "data"
    )

    return state

# ============================================================
# INFORMATIVE NODE
# ============================================================

def informative_node(
    state: GraphState
):

    informative = procesar_informativo(
        state
    )

    state["informative"] = informative

    state["rag_chunks"] = informative.get(
        "rag_chunks",
        []
    )

    state.setdefault("active_agents", []).append(
        "informative"
    )

    return state

# ============================================================
# RESPONSE NODE
# ============================================================

def response_node(
    state: GraphState
):

    # ========================================================
    # DATA RESPONSE PRIORITY
    # ========================================================

    data_response = state.get(
        "data_response",
        {}
    )

    if data_response.get(
        "message"
    ):

        state["response"] = data_response[
            "message"
        ]

        return state

    # ========================================================
    # GENERATE RESPONSE
    # ========================================================

    response = generar_respuesta_final(

        contexto=state,

        texto_usuario=state.get(
            "input",
            ""
        ),

        agentes=state.get(
            "active_agents",
            []
        ),

        rag_chunks=state.get(
            "rag_chunks",
            []
        )
    )

    # ========================================================
    # COMMERCIAL HOOK
    # ========================================================

    commercial = state.get(
        "commercial",
        {}
    )

    hook = commercial.get(
        "hook"
    )

    if hook:

        response += (
            f"\n\n{hook}"
        )

    state["response"] = response

    return state

# ============================================================
# BUILD GRAPH
# ============================================================

workflow = StateGraph(
    GraphState
)

# ============================================================
# NODES
# ============================================================

workflow.add_node(
    "intent",
    intent_node
)

workflow.add_node(
    "qualification",
    qualification_node
)

workflow.add_node(
    "commercial",
    commercial_node
)

workflow.add_node(
    "data",
    data_node
)

workflow.add_node(
    "informative",
    informative_node
)

workflow.add_node(
    "response",
    response_node
)

# ============================================================
# FLOW
# ============================================================

workflow.set_entry_point(
    "intent"
)

workflow.add_edge(
    "intent",
    "qualification"
)

workflow.add_edge(
    "qualification",
    "commercial"
)

workflow.add_edge(
    "commercial",
    "data"
)

workflow.add_edge(
    "data",
    "informative"
)

workflow.add_edge(
    "informative",
    "response"
)

# ============================================================
# END
# ============================================================

workflow.set_finish_point(
    "response"
)

# ============================================================
# COMPILE
# ============================================================

app = workflow.compile()
