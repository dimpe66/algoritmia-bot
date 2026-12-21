"""Empaqueta las fuentes versionadas y runtimes para Windows x64.

Ejecutar desde un entorno con las dependencias de requirements.txt instaladas.
Conserva metadatos y licencias de las distribuciones Python utilizadas.
"""
from __future__ import annotations

import argparse
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--swipl", type=Path, default=Path(r"C:\Program Files\swipl"))
    args = parser.parse_args()
    output = ROOT / "dist" / f"algoritmia-bot-{args.version}-Windows-portable"
    if output.exists():
        raise SystemExit(f"El destino ya existe: {output}")
    output.mkdir(parents=True)
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    for name in filter(None, tracked):
        source = ROOT / name
        if source.is_file():
            destination = output / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
            # cmd.exe puede interpretar mal los lotes con saltos LF. Garantizar
            # CRLF incluso si el checkout de Git o un editor cambia el formato.
            if source.suffix.lower() in {".cmd", ".bat"}:
                content = source.read_bytes().replace(b"\r\n", b"\n")
                destination.write_bytes(content.replace(b"\n", b"\r\n"))
    runtime = output / "runtime" / "python"
    runtime.mkdir(parents=True)
    archive = ROOT / "dist" / "python-3.12.10-embed-amd64.zip"
    if not archive.exists():
        urllib.request.urlretrieve("https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip", archive)
    with zipfile.ZipFile(archive) as package:
        package.extractall(runtime)
    (runtime / "python312._pth").write_text("python312.zip\n.\nLib/site-packages\n..\\..\\\nimport site\n", encoding="utf-8")
    target = runtime / "Lib" / "site-packages"
    pending = [Requirement(line) for line in (ROOT / "requirements.txt").read_text().splitlines() if line.strip() and not line.startswith("#")]
    installed = {}
    while pending:
        requirement = pending.pop()
        if requirement.marker and not requirement.marker.evaluate({"extra": ""}):
            continue
        dist = metadata.distribution(requirement.name)
        name = dist.metadata["Name"]
        if name in installed:
            continue
        if dist.version not in requirement.specifier:
            raise RuntimeError(f"Versión incompatible: {requirement}, instalada {dist.version}")
        installed[name] = dist.version
        for entry in dist.files or []:
            if ".." in entry.parts or "__pycache__" in entry.parts or str(entry).endswith(".pyc"):
                continue
            source = Path(dist.locate_file(entry))
            if source.is_file():
                destination = target / entry
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        pending.extend(Requirement(value) for value in dist.requires or [])
    shutil.copytree(args.swipl, output / "runtime" / "swipl", ignore=shutil.ignore_patterns("Uninstall.exe"))
    manifest = {"version": args.version, "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "python": "3.12.10", "packages": dict(sorted(installed.items()))}
    (output / "VERSION.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output / "LEEME.txt").write_text(
        "CONFIGURADOR DE PC — WINDOWS 64 BITS\n\n"
        "1. Extraé TODO el ZIP en una carpeta donde puedas escribir.\n"
        "2. Abrí INICIAR.cmd con doble clic.\n"
        "3. Se abre el navegador. Mantené la consola abierta; Ctrl+C detiene la app.\n\n"
        "Incluye Python, SWI-Prolog y dependencias. No requiere instalación ni internet para el configurador.\n"
        "Si el puerto 7860 está ocupado, busca otro automáticamente.\n"
        "El catálogo se guarda en data/components.json. No ejecutes desde dentro del ZIP.\n"
        "Informe: docs/informe_final.pdf. Código fuente incluido.\n\n"
        "Licencias: runtime/python/LICENSE.txt; runtime/swipl/LICENSE y documentación;\n"
        "metadatos *.dist-info de paquetes Python; web/vendor/THREE-LICENSE.txt; web/icons/LICENSE.md.\n"
        "Fuentes de runtimes: https://www.python.org/ftp/python/3.12.10/ y https://www.swi-prolog.org/\n",
        encoding="utf-8")
    print(f"Paquete preparado: {output}\nDistribuciones Python: {len(installed)}", flush=True)


if __name__ == "__main__":
    main()
