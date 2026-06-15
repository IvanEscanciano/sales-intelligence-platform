# ============================================================
# RUN ALL - SALESINTELLIGENCEPLATFORM
# FASTAPI + ANGULAR ONLY
# ============================================================

import os
import sys
import time
import shutil
import signal
import socket
import subprocess
import webbrowser
import urllib.error
import urllib.request
from pathlib import Path


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_ROOT = PROJECT_ROOT / "src"
ANGULAR_ROOT = SRC_ROOT / "frontend-angular"
VENV_PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
BACKEND_PYTHON = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable


# ============================================================
# URLS
# ============================================================

FASTAPI_URL = "http://127.0.0.1:8000"
FASTAPI_HEALTH_URL = "http://127.0.0.1:8000/health"
FASTAPI_DOCS_URL = "http://127.0.0.1:8000/docs"
ANGULAR_URL = "http://127.0.0.1:4200"
ANGULAR_PANEL_URL = "http://127.0.0.1:4200/dashboard"
ANGULAR_CHAT_URL = "http://127.0.0.1:4200/chat"


# ============================================================
# ENV
# ============================================================

ENV = os.environ.copy()

pythonpath_parts = [
    str(PROJECT_ROOT),
    str(SRC_ROOT),
]

existing_pythonpath = ENV.get("PYTHONPATH")

if existing_pythonpath:
    pythonpath_parts.append(existing_pythonpath)

ENV["PYTHONPATH"] = os.pathsep.join(pythonpath_parts)
ENV["PYTHONUTF8"] = "1"
ENV["PYTHONIOENCODING"] = "utf-8"
ENV["NG_CLI_ANALYTICS"] = "false"
ENV["NG_FORCE_TTY"] = "false"
ENV["CI"] = "1"

NODE_ROOT = Path("C:/Program Files/nodejs")

if NODE_ROOT.exists():
    ENV["PATH"] = str(NODE_ROOT) + os.pathsep + ENV.get("PATH", "")


# ============================================================
# COMMAND HELPERS
# ============================================================

def get_npm_command():
    """
    Devuelve el comando correcto de npm según el sistema operativo.
    En Windows suele ser npm.cmd; en Linux/Mac suele ser npm.
    """

    npm_cmd = shutil.which("npm")

    if npm_cmd:
        return npm_cmd

    npm_cmd = shutil.which("npm.cmd")

    if npm_cmd:
        return npm_cmd

    common_npm = Path("C:/Program Files/nodejs/npm.cmd")

    if common_npm.exists():
        return str(common_npm)

    return None


def puerto_ocupado(host: str, port: int) -> bool:
    """
    Comprueba si un puerto está ocupado.
    Sirve para avisar si FastAPI o Angular ya están levantados.
    """

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(1)

        resultado = sock.connect_ex((host, port))

        return resultado == 0


def esperar_segundos(segundos: int):
    """
    Espera visual simple para dar tiempo a que arranquen los procesos.
    """

    for restante in range(segundos, 0, -1):
        print(f"⏳ Esperando arranque... {restante}s", end="\r")
        time.sleep(1)

    print(" " * 40, end="\r")


def comprobar_proceso(nombre: str, proceso: subprocess.Popen) -> bool:
    """
    Comprueba si un proceso sigue vivo.
    """

    codigo = proceso.poll()

    if codigo is None:
        print(f"✅ {nombre} levantado correctamente")
        return True

    print(f"❌ {nombre} se ha cerrado con código {codigo}")
    return False


def esperar_url(nombre: str, url: str, proceso: subprocess.Popen, timeout: int) -> bool:
    """
    Espera a que un servicio responda HTTP antes de abrir navegador.
    """

    inicio = time.time()

    while time.time() - inicio < timeout:
        if proceso.poll() is not None:
            print(f"ERROR: {nombre} se ha cerrado antes de estar listo")
            return False

        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status < 500:
                    print(f"OK: {nombre} responde en {url}")
                    return True

        except urllib.error.HTTPError as exc:
            if exc.code < 500:
                print(f"OK: {nombre} responde en {url}")
                return True

        except Exception:
            pass

        print(f"Esperando {nombre} en {url}...", end="\r")
        time.sleep(1)

    print()
    print(f"ERROR: {nombre} no respondio en {timeout}s: {url}")
    return False


def terminar_proceso(nombre: str, proceso: subprocess.Popen):
    """
    Termina un proceso de forma segura.
    """

    if not proceso:
        return

    if proceso.poll() is not None:
        return

    print(f"🛑 Cerrando {nombre}...")

    try:
        if os.name == "nt":
            proceso.terminate()
        else:
            os.killpg(
                os.getpgid(proceso.pid),
                signal.SIGTERM
            )

    except Exception:
        try:
            proceso.kill()
        except Exception:
            pass


# ============================================================
# VALIDATIONS
# ============================================================

def validar_estructura():
    """
    Valida que exista la estructura mínima necesaria.
    """

    errores = []

    if not SRC_ROOT.exists():
        errores.append(
            f"No existe la carpeta src: {SRC_ROOT}"
        )

    backend_main = SRC_ROOT / "backend" / "main.py"

    if not backend_main.exists():
        errores.append(
            f"No existe backend/main.py: {backend_main}"
        )

    if not ANGULAR_ROOT.exists():
        errores.append(
            f"No existe la carpeta frontend-angular: {ANGULAR_ROOT}"
        )

    angular_json = ANGULAR_ROOT / "angular.json"
    package_json = ANGULAR_ROOT / "package.json"

    if not angular_json.exists():
        errores.append(
            f"No existe angular.json: {angular_json}"
        )

    if not package_json.exists():
        errores.append(
            f"No existe package.json: {package_json}"
        )

    npm_cmd = get_npm_command()

    if not npm_cmd:
        errores.append(
            "No se encontró npm. Instala Node.js o revisa que npm esté en el PATH."
        )

    if errores:
        print("\n❌ ERRORES DE ESTRUCTURA\n")

        for error in errores:
            print(f"- {error}")

        print()

        raise RuntimeError(
            "La estructura del proyecto no está lista para arrancar."
        )


# ============================================================
# COMMANDS
# ============================================================

def construir_fastapi_cmd():
    """
    Comando de arranque del backend FastAPI.
    Se ejecuta desde src para que backend.main:app resuelva correctamente.
    """

    return [
        BACKEND_PYTHON,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
        "--reload",
    ]


def construir_angular_cmd():
    """
    Comando de arranque de Angular.
    Usa npm start si existe script start en package.json.
    En caso normal de Angular, npm start suele lanzar ng serve.
    """

    npm_cmd = get_npm_command()

    return [
        npm_cmd,
        "start",
        "--",
        "--host",
        "127.0.0.1",
        "--port",
        "4200",
    ]


# ============================================================
# STARTERS
# ============================================================

def levantar_fastapi():
    """
    Levanta FastAPI.
    """

    if puerto_ocupado("127.0.0.1", 8000):
        print(
            "⚠️ El puerto 8000 ya está ocupado. "
            "Puede que FastAPI ya esté levantado."
        )

    print("⚡ Levantando backend FastAPI...")

    proceso = subprocess.Popen(
        construir_fastapi_cmd(),
        cwd=SRC_ROOT,
        env=ENV
    )

    return proceso


def levantar_angular():
    """
    Levanta Angular.
    """

    if puerto_ocupado("127.0.0.1", 4200):
        print(
            "⚠️ El puerto 4200 ya está ocupado. "
            "Puede que Angular ya esté levantado."
        )

    print("🅰️ Levantando frontend Angular...")

    proceso = subprocess.Popen(
        construir_angular_cmd(),
        cwd=ANGULAR_ROOT,
        env=ENV,
        shell=False
    )

    return proceso


# ============================================================
# MAIN
# ============================================================

def main():
    print("\n===================================")
    print("🚀 INICIANDO SALESINTELLIGENCEPLATFORM")
    print("===================================\n")

    print("📌 Arquitectura activa:")
    print("✅ FastAPI backend")
    print("✅ Angular frontend")
    print("❌ Flask desactivado")
    print()

    print("📌 PROJECT_ROOT:")
    print(PROJECT_ROOT)
    print()

    print("📌 SRC_ROOT:")
    print(SRC_ROOT)
    print()

    print("📌 ANGULAR_ROOT:")
    print(ANGULAR_ROOT)
    print()

    print("📌 PYTHONPATH:")
    print(ENV["PYTHONPATH"])
    print()

    # ========================================================
    # VALIDAR
    # ========================================================

    validar_estructura()

    procesos = []

    fastapi_process = None
    angular_process = None

    try:
        # ====================================================
        # FASTAPI
        # ====================================================

        fastapi_process = levantar_fastapi()

        procesos.append(
            ("FastAPI", fastapi_process)
        )

        # ====================================================
        # ANGULAR
        # ====================================================

        angular_process = levantar_angular()

        procesos.append(
            ("Angular", angular_process)
        )

        # ====================================================
        # WAIT
        # ====================================================

        print("\n⏳ Esperando arranque completo...\n")

        # ====================================================
        # CHECK
        # ====================================================

        fastapi_process_alive = comprobar_proceso(
            "Backend FastAPI",
            fastapi_process
        )

        angular_process_alive = comprobar_proceso(
            "Frontend Angular",
            angular_process
        )

        fastapi_ok = (
            fastapi_process_alive
            and esperar_url(
                "Backend FastAPI",
                FASTAPI_HEALTH_URL,
                fastapi_process,
                60
            )
        )

        angular_ok = (
            angular_process_alive
            and esperar_url(
                "Frontend Angular",
                ANGULAR_URL,
                angular_process,
                120
            )
        )

        # ====================================================
        # OPEN
        # ====================================================

        if fastapi_ok:
            print(f"\n🔌 FastAPI:\n{FASTAPI_URL}")
            print(f"\n📘 FastAPI Docs:\n{FASTAPI_DOCS_URL}")

        if angular_ok:
            print(f"\n🌐 Angular:\n{ANGULAR_URL}")
            print(f"\nPanel comercial:\n{ANGULAR_PANEL_URL}")
            print(f"\nChat conversacional:\n{ANGULAR_CHAT_URL}")
            webbrowser.open(ANGULAR_PANEL_URL)
            webbrowser.open_new_tab(ANGULAR_CHAT_URL)

        # ====================================================
        # READY
        # ====================================================

        print("\n===================================")

        if fastapi_ok and angular_ok:
            print("✅ SISTEMA SALESINTELLIGENCEPLATFORM OPERATIVO")
        else:
            print("⚠️ SISTEMA INICIADO CON ERRORES")

        print("===================================\n")

        print(f"{'✅' if fastapi_ok else '❌'} Backend FastAPI")
        print(f"{'✅' if angular_ok else '❌'} Frontend Angular")

        print("\nPulsa CTRL + C para cerrar todo.\n")

        # ====================================================
        # LOOP
        # ====================================================

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n🛑 Cerrando sistema...\n")

    except Exception as e:
        print("\n❌ ERROR GENERAL EN RUN_ALL")
        print(f"{type(e).__name__}: {e}")

    finally:
        for nombre, proceso in procesos:
            terminar_proceso(
                nombre,
                proceso
            )

        print("\n✅ Sistema cerrado.")


# ============================================================
# ENTRYPOINT
# ============================================================

if __name__ == "__main__":
    main()
