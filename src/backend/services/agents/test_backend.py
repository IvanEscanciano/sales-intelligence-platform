# ============================================================
# TEST BACKEND DIRECTO (SIN FRONTEND)
# ============================================================

from services.agents.orchestrator import procesar_mensaje


def test():

    print("===================================")
    print(" 🤖 TEST BACKEND (modo consola)")
    print(" Escribe 'salir' para terminar")
    print("===================================\n")

    contexto = {
        "input": "",
        "history": [],
        "session": {}
    }

    while True:

        user_input = input("👤 Tú: ")

        if user_input.lower() in ["salir", "exit"]:
            print("\n👋 Fin de la prueba")
            break

        contexto["input"] = user_input

        contexto = procesar_mensaje(contexto)

        print("\n🤖 Bot:", contexto.get("response"))
        print("\n-----------------------------------\n")


if __name__ == "__main__":
    test()