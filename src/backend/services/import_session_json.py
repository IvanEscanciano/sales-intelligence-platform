# ============================================================
# IMPORT SESSION JSON V2 - AUTO IMPORT EXECUTOR
# ============================================================

import sys
from pathlib import Path

# ============================================================
# PATHS
# ============================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

SRC_ROOT = Path(__file__).resolve().parents[2]

for import_root in (

    REPO_ROOT,

    SRC_ROOT
):

    if str(import_root) not in sys.path:

        sys.path.insert(
            0,
            str(import_root)
        )

# ============================================================
# APP
# ============================================================

from src.app import create_app

# ============================================================
# IMPORT SERVICE
# ============================================================

from backend.services.session_import_service import (
    import_session_json_file
)

# ============================================================
# MAIN
# ============================================================

def main():

    default_json_path = (

        SRC_ROOT
        / "backend"
        / "services"
        / "agents"
        / "db_simulada.json"
    )

    # ========================================================
    # JSON PATH
    # ========================================================

    json_path = (

        Path(sys.argv[1]).resolve()

        if len(sys.argv) > 1

        else default_json_path
    )

    # ========================================================
    # VALIDAR
    # ========================================================

    if not json_path.exists():

        raise FileNotFoundError(
            f"No existe el JSON: {json_path}"
        )

    # ========================================================
    # APP
    # ========================================================

    app = create_app()

    # ========================================================
    # IMPORT
    # ========================================================

    with app.app_context():

        result = import_session_json_file(

            json_path,

            source="import_session_json_script"
        )

    # ========================================================
    # MULTI SESSION
    # ========================================================

    if "results" in result:

        print(
            "\n================================="
        )

        print(
            "✅ IMPORTACIÓN COMPLETADA"
        )

        print(
            "================================="
        )

        print(
            f"\nSesiones importadas: "
            f"{result['imported_sessions']}"
        )

        if result["results"]:

            latest = result["results"][-1]

            print(
                f"\nÚltimo lead: "
                f"{latest['lead_id']}"
            )

            print(
                f"Última sesión: "
                f"{latest['session_id']}"
            )

            print(
                f"Última conversación: "
                f"{latest['conversation_id']}"
            )

            print(
                f"Mensajes importados: "
                f"{latest['messages_imported']}"
            )

            print(
                f"Intereses importados: "
                f"{latest['interests_imported']}"
            )

            print(
                f"Estado lead: "
                f"{latest['lead_status']}"
            )

        return

    # ========================================================
    # SINGLE SESSION
    # ========================================================

    print(
        "\n================================="
    )

    print(
        "✅ IMPORTACIÓN COMPLETADA"
    )

    print(
        "================================="
    )

    print(
        f"\nLead importado: "
        f"{result['lead_id']}"
    )

    print(
        f"Sesión importada: "
        f"{result['session_id']}"
    )

    print(
        f"Conversación importada: "
        f"{result['conversation_id']}"
    )

    print(
        f"Mensajes importados: "
        f"{result['messages_imported']}"
    )

    print(
        f"Intereses importados: "
        f"{result['interests_imported']}"
    )

    print(
        f"RGPD: "
        f"{'true' if result['gdpr_consent'] else 'false'}"
    )

    print(
        f"Estado lead: "
        f"{result['lead_status']}"
    )

# ============================================================
# ENTRYPOINT
# ============================================================

if __name__ == "__main__":

    main()
