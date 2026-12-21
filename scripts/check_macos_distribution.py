"""Audita integridad, firmas y aceptación de la descarga publicada en macOS."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile


def inspect(command):
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return {"command": command, "returncode": None, "error": "timeout"}
    return {"command": command, "returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v2.0.3")
    args = parser.parse_args()
    assert platform.system() == "Darwin"
    root = Path.cwd()
    output = root / ".artifacts/macos-distribution"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="Auditoria Mac descarga ") as temp:
        work = Path(temp)
        subprocess.run(["gh", "release", "download", args.version, "--pattern", "*macOS-arm64-portable.zip", "--pattern", "validacion-macOS-arm64.json", "--dir", str(work)], check=True)
        archive, = work.glob("*.zip")
        validation = json.loads((work / "validacion-macOS-arm64.json").read_text())
        with archive.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        assert digest == validation["sha256"], "La descarga no coincide con el SHA256 publicado"
        destination = work / "extraido"
        subprocess.run(["ditto", "-x", "-k", str(archive), str(destination)], check=True)
        package, = (path for path in destination.iterdir() if path.name != "__MACOSX")
        package = package.resolve()
        targets = {
            "launcher": package / "INICIAR.command",
            "python": (package / "runtime/python/bin/python3").resolve(),
            "prolog_app": package / "runtime/Applications/swipl-win.app",
            "prolog_framework": package / "runtime/Library/Frameworks/swipl.framework",
        }
        results = {"os": platform.mac_ver()[0], "sha256": digest, "archive_integrity": "passed",
                   "gatekeeper": inspect(["spctl", "--status"]), "targets": {}}
        for name, path in targets.items():
            result = {"path": str(path.relative_to(package)), "mode": oct(path.stat().st_mode & 0o777),
                      "signing_info": inspect(["codesign", "--display", "--verbose=4", str(path)]),
                      "signature_integrity": inspect(["codesign", "--verify", "--deep", "--strict", "--verbose=4", str(path)]),
                      "policy_assessment": inspect(["spctl", "--assess", "--type", "execute", "--verbose=4", str(path)])}
            results["targets"][name] = result
            print(name, json.dumps(result, ensure_ascii=False), flush=True)
            (output / "distribution-audit.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
