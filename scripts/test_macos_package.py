"""Extrae el ZIP final y prueba sus runtimes y su lanzador real en macOS."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("Las pruebas del paquete requieren macOS.")
    archive = args.archive.resolve()
    evidence = ROOT / ".artifacts" / f"macOS-{platform.machine()}"
    evidence.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="Prueba Mac con espacios á ") as temp:
        destination = Path(temp)
        subprocess.run(["ditto", "-x", "-k", str(archive), str(destination)], check=True)
        package, = (path for path in destination.iterdir() if path.is_dir() and path.name != "__MACOSX")
        manifest = json.loads((package / "VERSION.json").read_text(encoding="utf-8"))
        assert manifest["architecture"] == platform.machine()
        python = package / "runtime" / "python" / "bin" / "python3"
        launcher = package / "INICIAR.command"
        assert os.access(launcher, os.X_OK), "El ZIP perdió el permiso de ejecución del lanzador"
        assert b"\r" not in launcher.read_bytes(), "El lanzador de macOS debe usar LF"
        env = {**os.environ, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "RUN_SLOW_TESTS": "1",
               "APP_PORT": "7863", "APP_URL": "http://127.0.0.1:7863",
               "PC_BUILDER_NO_BROWSER": "1", "GRADIO_ANALYTICS_ENABLED": "False"}
        # Eliminar ayudas del runner que ocultarían un runtime incompleto.
        for name in ("PYTHONHOME", "PYTHONPATH", "SWI_HOME_DIR", "LIBSWIPL_PATH", "DYLD_LIBRARY_PATH", "DYLD_FRAMEWORK_PATH"):
            env.pop(name, None)
        results = evidence / "pytest.xml"
        code = (
            "import sys; from pathlib import Path; sys.path.insert(0,str(Path.cwd())); "
            "from src.portable_runtime import configure_runtime; configure_runtime(Path.cwd()); "
            "from src.expert_engine import ExpertEngine; from src.prolog_bridge import PrologBridge; "
            "engine=ExpertEngine('data/components.json'); bridge=PrologBridge(engine,'prolog/knowledge_base.pl','prolog/generated_facts.pl'); "
            "assert bridge.connect(), bridge.error; "
            "assert bridge.query(\"compatible_cpu_mb('ryzen_7_7700', MB)\"), 'Prolog no devuelve soluciones'; "
            "import pytest; raise SystemExit(pytest.main(sys.argv[1:]))"
        )
        subprocess.run([str(python), "-I", "-c", code, "tests", "-q", "-rs", "-p", "no:cacheprovider", f"--junitxml={results}"], cwd=package, env=env, check=True)
        suites = list(ET.parse(results).getroot().iter("testsuite"))
        counts = {key: sum(int(suite.get(key, 0)) for suite in suites) for key in ("tests", "failures", "errors", "skipped")}
        assert counts["tests"] >= 194 and not any(counts[key] for key in ("failures", "errors", "skipped")), counts
        log_path = evidence / "launcher.log"
        with log_path.open("wb") as log:
            process = subprocess.Popen([str(launcher)], cwd=destination, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                for _ in range(180):
                    if process.poll() is not None:
                        raise RuntimeError(log_path.read_text(encoding="utf-8", errors="replace"))
                    try:
                        with urllib.request.urlopen(env["APP_URL"] + "/config", timeout=2) as response:
                            assert json.load(response)["components"]
                        break
                    except OSError:
                        time.sleep(0.5)
                else:
                    raise RuntimeError("El lanzador no publicó la aplicación en 90 segundos")
                for script in ("check_ui.py", "check_scene_ux.py", "check_turing_ui.py"):
                    subprocess.run([sys.executable, str(ROOT / "scripts" / script)], env={**os.environ, "APP_URL": env["APP_URL"]}, cwd=ROOT, check=True, timeout=360)
            finally:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
    with archive.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    validation = {"archive": archive.name, "sha256": digest, "manifest": manifest,
                  "os": platform.mac_ver()[0], "architecture": platform.machine(), "pytest": counts,
                  "launcher": "INICIAR.command, ruta con espacios y acento, PATH sin Homebrew/Python externo",
                  "ui": ["check_ui.py", "check_scene_ux.py", "check_turing_ui.py"]}
    output = archive.parent / f"validacion-macOS-{platform.machine()}.json"
    output.write_text(json.dumps(validation, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Paquete verificado: {output}", flush=True)


if __name__ == "__main__":
    main()
