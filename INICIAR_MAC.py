"""Inicia con Python y SWI-Prolog instalados desde sus instaladores oficiales."""
from pathlib import Path
import hashlib
import os
import runpy
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv-macos"


def main():
    if sys.platform != "darwin" or sys.version_info[:2] != (3, 12):
        raise SystemExit("Usá Python 3.12 del instalador oficial de python.org.")
    os.chdir(ROOT)
    framework = Path("/Library/Frameworks/swipl.framework/Versions/A")
    homes = list(framework.rglob("boot.prc")) if framework.is_dir() else []
    if len(homes) != 1:
        raise SystemExit("Primero instalá el paquete oficial de SWI-Prolog para macOS.")
    os.environ["SWI_HOME_DIR"] = str(homes[0].parent)
    os.environ["LIBSWIPL_PATH"] = str(framework / "swipl")
    os.environ["PATH"] = "/Applications/swipl-win.app/Contents/MacOS:" + os.environ.get("PATH", "")
    python = VENV / "bin/python3"
    if sys.prefix == sys.base_prefix:
        if not python.exists():
            subprocess.run([sys.executable, "-I", "-m", "venv", str(VENV)], check=True)
        digest = hashlib.sha256((ROOT / "requirements.txt").read_bytes()).hexdigest()
        marker = VENV / "requirements.sha256"
        if not marker.exists() or marker.read_text() != digest:
            print("Instalando dependencias; la primera ejecución requiere internet.", flush=True)
            subprocess.run([str(python), "-I", "-m", "pip", "install", "--only-binary=:all:", "-r", str(ROOT / "requirements.txt")], check=True)
            marker.write_text(digest)
        raise SystemExit(subprocess.call([str(python), "-I", str(Path(__file__).resolve()), *sys.argv[1:]]))
    sys.path.insert(0, str(ROOT))
    from src.expert_engine import ExpertEngine
    from src.prolog_bridge import PrologBridge
    bridge = PrologBridge(ExpertEngine(ROOT / "data/components.json"), ROOT / "prolog/knowledge_base.pl", ROOT / "prolog/generated_facts.pl")
    if not bridge.connect():
        raise SystemExit(f"No se pudo iniciar Prolog: {bridge.error}")
    assert bridge.query("compatible_cpu_mb('ryzen_7_7700', MB)")
    if "--check" in sys.argv:
        print("OK: Python instalado, entorno de dependencias y consulta Prolog.")
        return
    if "--test" in sys.argv:
        import pytest
        raise SystemExit(pytest.main(["tests", "-q", "-rs"]))
    for port in range(7860, 7900):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
                break
            except OSError:
                continue
    else:
        raise SystemExit("No hay un puerto disponible entre 7860 y 7899.")
    os.environ.update(APP_PORT=str(port), GRADIO_SERVER_NAME="127.0.0.1", GRADIO_SHARE="0", GRADIO_ANALYTICS_ENABLED="False")
    url = f"http://127.0.0.1:{port}"
    print(f"Configurador: {url}. Ctrl+C detiene la aplicación.", flush=True)
    def open_browser():
        for _ in range(180):
            try:
                with urllib.request.urlopen(url + "/config", timeout=2):
                    if os.environ.get("PC_BUILDER_NO_BROWSER") != "1":
                        webbrowser.open(url)
                    return
            except OSError:
                time.sleep(0.5)
    threading.Thread(target=open_browser, daemon=True).start()
    runpy.run_path(str(ROOT / "app.py"), run_name="__main__")


if __name__ == "__main__":
    main()
