"""Adjunta los paquetes macOS al release sólo si ambos pasaron las pruebas."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--directory", type=Path, required=True)
    args = parser.parse_args()
    repo = os.environ.get("GITHUB_REPOSITORY", "dimpe66/algoritmia-bot")
    directory = args.directory
    assets = []
    checksums = []
    summaries = []
    for arch in ("arm64", "x86_64"):
        validation_path = directory / f"validacion-macOS-{arch}.json"
        validation = json.loads(validation_path.read_text(encoding="utf-8"))
        manifest = validation["manifest"]
        assert manifest["version"] == args.version and manifest["architecture"] == arch
        assert manifest["commit"] == os.environ["GITHUB_SHA"]
        assert not any(validation["pytest"][key] for key in ("failures", "errors", "skipped"))
        archive = directory / validation["archive"]
        with archive.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        assert digest == validation["sha256"]
        checksums.append(f"{digest}  {archive.name}")
        assets.extend((archive, validation_path))
        summaries.append(f"- {arch}: macOS {validation['os']}, {validation['pytest']['tests']} pruebas aprobadas sin omisiones; lanzador real, Prolog y tres recorridos de interfaz aprobados.")
    checksum_path = directory / "MACOS-SHA256SUMS.txt"
    checksum_path.write_text("\n".join(checksums) + "\n", encoding="utf-8")
    assets.append(checksum_path)
    release = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}/releases/tags/{args.version}"], text=True))
    subprocess.run(["gh", "release", "upload", args.version, "--repo", repo, "--clobber", *(str(path) for path in assets)], check=True)
    marker = "<!-- macos-packages -->"
    body = (release.get("body") or "").split(marker)[0].rstrip()
    run_url = f"https://github.com/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    notes = ("\n\n" + marker + "\n## Paquetes para macOS\n\n"
             "Descargá **macOS-arm64-portable.zip** para Apple Silicon (M1 y posteriores) o **macOS-x86_64-portable.zip** para Intel. Extraé todo y abrí **INICIAR.command**. Incluyen Python, SWI-Prolog y dependencias; el configurador funciona sin instalar herramientas y sin conexión.\n\n"
             "Probados en macOS 15. No se garantiza compatibilidad con versiones anteriores. El lanzador del proyecto no tiene firma Developer ID ni notarización; si macOS bloquea la apertura, revisá Privacidad y seguridad y autorizá sólo si confiás en esta descarga.\n\n"
             + "\n".join(summaries) + f"\n\n[Registro de compilación y pruebas]({run_url}). Los JSON adjuntos registran el commit y los runtimes de los paquetes macOS; los adjuntos Windows conservan su versión original. Se adjunta MACOS-SHA256SUMS.txt.\n")
    notes_path = directory / "release-notes.md"
    notes_path.write_text(body + notes, encoding="utf-8")
    subprocess.run(["gh", "release", "edit", args.version, "--repo", repo, "--notes-file", str(notes_path)], check=True)


if __name__ == "__main__":
    main()
