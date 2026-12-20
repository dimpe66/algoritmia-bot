"""Inicio local del paquete portable de Windows, sin instalación del sistema."""
from __future__ import annotations

import os
from pathlib import Path
import runpy
import socket
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent


def main() -> None:
    os.chdir(ROOT)
    runtime = ROOT / "runtime" / "swipl"
    dll_directory = None
    if runtime.is_dir():
        os.environ["SWI_HOME_DIR"] = str(runtime)
        os.environ["PATH"] = str(runtime / "bin") + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            dll_directory = os.add_dll_directory(str(runtime / "bin"))
    os.environ["GRADIO_SHARE"] = "0"
    os.environ["GRADIO_SERVER_NAME"] = "127.0.0.1"
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    requested = os.environ.get("APP_PORT")
    for port in ([int(requested)] if requested else range(7860, 7900)):
        try:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
            break
        except OSError:
            if requested:
                raise RuntimeError(f"El puerto {port} está ocupado. Cerrá la otra instancia o elegí APP_PORT.")
    else:
        raise RuntimeError("No hay un puerto local disponible entre 7860 y 7899.")
    os.environ["APP_PORT"] = str(port)
    url = f"http://127.0.0.1:{port}"
    print(f"Configurador de PC: {url}\nMantené esta ventana abierta. Para salir: Ctrl+C.", flush=True)

    def open_browser() -> None:
        for _ in range(120):
            try:
                with urllib.request.urlopen(url + "/config", timeout=1):
                    if os.environ.get("PC_BUILDER_NO_BROWSER") != "1":
                        webbrowser.open(url)
                    return
            except (OSError, TimeoutError):
                time.sleep(0.5)

    threading.Thread(target=open_browser, daemon=True).start()
    try:
        runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
    finally:
        if dll_directory is not None:
            dll_directory.close()


if __name__ == "__main__":
    main()
