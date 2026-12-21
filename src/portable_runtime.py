"""Conecta los runtimes incluidos antes de importar PySwip."""
from __future__ import annotations

import json
import os
from pathlib import Path


def configure_runtime(root: Path):
    mac_config = root / "runtime" / "macos.json"
    if mac_config.is_file():
        config = json.loads(mac_config.read_text(encoding="utf-8"))
        os.environ["SWI_HOME_DIR"] = str(root / config["swipl_home"])
        os.environ["LIBSWIPL_PATH"] = str(root / config["swipl_library"])
        os.environ["PATH"] = str(root / config["swipl_bin"]) + os.pathsep + os.environ.get("PATH", "")
        return None
    runtime = root / "runtime" / "swipl"
    if runtime.is_dir():
        os.environ["SWI_HOME_DIR"] = str(runtime)
        os.environ["PATH"] = str(runtime / "bin") + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            return os.add_dll_directory(str(runtime / "bin"))
    return None
