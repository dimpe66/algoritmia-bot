"""Construye en macOS un ZIP relocatable, sin Homebrew ni Python del sistema."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PYTHON_VERSION = "3.12.16"
PYTHON_BUILD = "20261215"
PYTHON_SHA256 = {
    "arm64": "8f49cf65aeaf5f9e412ba809c8fd298bdd062e51995dcbe68fc566d70495ead4",
    "x86_64": "b97d29d167d50b9e266b853edfcf8a2ff7923fb063cdf72c7e8f62e4ea9fc2f6",
}
SWIPL_URL = "https://www.swi-prolog.org/download/stable/bin/swipl-11.0.3-1.fat.pkg"
SWIPL_SHA256 = "31cd98e5dca30c55144ef5c986c9ee6b1b6ca7871c52a2f87db6ae35e2bc87cf"


def download(url: str, destination: Path, checksum: str) -> None:
    print(f"Descargando {url}", flush=True)
    urllib.request.urlretrieve(url, destination)
    with destination.open("rb") as source:
        actual = hashlib.file_digest(source, "sha256").hexdigest()
    if actual != checksum:
        raise RuntimeError(f"SHA256 incorrecto: {destination.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("El paquete se construye y verifica en un runner macOS.")
    arch = platform.machine()
    if arch not in PYTHON_SHA256:
        parser.error(f"Arquitectura no soportada: {arch}")
    output = ROOT / "dist" / f"algoritmia-bot-{args.version}-macOS-{arch}-portable"
    output.mkdir(parents=True, exist_ok=False)
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    for name in filter(None, tracked):
        source = ROOT / name
        if source.is_file() and not name.startswith(".github/"):
            destination = output / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
    launcher = output / "INICIAR.command"
    launcher.write_bytes(launcher.read_bytes().replace(b"\r\n", b"\n"))
    launcher.chmod(0o755)
    runtime = output / "runtime"
    runtime.mkdir()
    triple = "aarch64" if arch == "arm64" else "x86_64"
    python_url = (f"https://github.com/astral-sh/python-build-standalone/releases/download/{PYTHON_BUILD}/"
                  f"cpython-{PYTHON_VERSION}%2B{PYTHON_BUILD}-{triple}-apple-darwin-install_only.tar.gz")
    with tempfile.TemporaryDirectory(prefix="macos-runtimes-") as temp:
        work = Path(temp)
        archive = work / "python.tar.gz"
        download(python_url, archive, PYTHON_SHA256[arch])
        with tarfile.open(archive) as package:
            package.extractall(runtime, filter="data")
        installer = work / "swipl.pkg"
        download(SWIPL_URL, installer, SWIPL_SHA256)
        expanded = work / "expanded"
        subprocess.run(["pkgutil", "--expand-full", str(installer), str(expanded)], check=True)
        frameworks = list(expanded.rglob("swipl.framework"))
        if len(frameworks) != 1:
            raise RuntimeError(f"Layout inesperado del instalador: {frameworks}")
        # Conservar el layout relativo del instalador: los ejecutables de la
        # app buscan Library/Frameworks mediante sus rpaths firmados.
        framework = runtime / "Library" / "Frameworks" / "swipl.framework"
        framework.parent.mkdir(parents=True)
        shutil.copytree(frameworks[0], framework, symlinks=True)
        applications = list(expanded.rglob("swipl-win.app"))
        if len(applications) != 1:
            raise RuntimeError(f"No se encuentra la aplicación CLI de SWI-Prolog: {applications}")
        application = runtime / "Applications" / "swipl-win.app"
        application.parent.mkdir(parents=True)
        shutil.copytree(applications[0], application, symlinks=True)
    homes = list((framework / "Versions" / "A").rglob("boot.prc"))
    if len(homes) != 1:
        raise RuntimeError(f"No se encuentra un único home de SWI-Prolog: {homes}")
    config = {
        "swipl_home": homes[0].parent.relative_to(output).as_posix(),
        "swipl_library": (framework / "Versions" / "A" / "swipl").relative_to(output).as_posix(),
        "swipl_bin": (application / "Contents" / "MacOS").relative_to(output).as_posix(),
    }
    for value in config.values():
        if not (output / value).exists():
            raise RuntimeError(f"Falta un recurso del framework: {value}")
    (runtime / "macos.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    python = runtime / "python" / "bin" / "python3"
    # Python ya busca dylibs en su propio lib/. Enlazar allí las dependencias
    # del framework evita modificar los binarios y sus firmas originales.
    python_lib = runtime / "python" / "lib"
    libraries = list((framework / "Versions" / "A" / "Frameworks").glob("*.dylib"))
    if not libraries:
        raise RuntimeError("El framework no incluye sus dependencias dylib")
    for library in libraries:
        link = python_lib / library.name
        if link.exists() or link.is_symlink():
            raise RuntimeError(f"Colisión de bibliotecas: {link.name}")
        link.symlink_to(os.path.relpath(library, python_lib))
    subprocess.run([str(python), "-I", "-m", "pip", "install", "--only-binary=:all:", "--no-compile", "-r", str(output / "requirements.txt")], check=True)
    packages = json.loads(subprocess.check_output([str(python), "-I", "-m", "pip", "list", "--format=json"], text=True))
    manifest = {
        "version": args.version,
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "platform": "macOS", "architecture": arch, "tested_os": platform.mac_ver()[0],
        "python": PYTHON_VERSION, "python_source": python_url, "python_sha256": PYTHON_SHA256[arch],
        "swipl": "11.0.3", "swipl_source": SWIPL_URL, "swipl_sha256": SWIPL_SHA256,
        "packages": {item["name"]: item["version"] for item in packages},
    }
    (output / "VERSION.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output / "LEEME-macOS.txt").write_text(
        f"CONFIGURADOR DE PC — macOS ({arch})\n\n"
        "Extraé todo el ZIP y abrí INICIAR.command con doble clic.\n"
        "Se abre el navegador; mantené Terminal abierto. Ctrl+C detiene la app.\n"
        "Incluye Python, SWI-Prolog, dependencias, fuentes e informe PDF.\n"
        "No requiere Homebrew, instalar dependencias ni internet para usar el configurador.\n"
        "Elegí arm64 para Apple Silicon (M1 y posteriores), x86_64 para Intel.\n"
        "Probado en macOS 15. No se garantiza compatibilidad con versiones anteriores.\n"
        "El lanzador del proyecto no está firmado con Developer ID ni notarizado.\n"
        "Si macOS bloquea la apertura, revisá Ajustes del Sistema > Privacidad y seguridad,\n"
        "y autorizá la apertura únicamente si confiás en la descarga de este repositorio.\n"
        "El catálogo se guarda en data/components.json; usá una carpeta con permiso de escritura.\n\n"
        "Licencias de Python: runtime/python; SWI-Prolog y dependencias: runtime/Library/Frameworks/swipl.framework;\n"
        "paquetes Python: sus directorios *.dist-info; web/vendor y web/icons.\n"
        "Fuentes de runtimes y hashes: VERSION.json.\n", encoding="utf-8")
    print(f"Paquete preparado: {output}", flush=True)


if __name__ == "__main__":
    main()
