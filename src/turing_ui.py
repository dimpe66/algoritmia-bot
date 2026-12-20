"""Puente entre una ejecución real de la MT y su escena 3D persistente."""
from dataclasses import asdict
from html import escape
import json
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from src.formal_models import SocketTuringMachine
from src.theme import COLORS


TURING_CSS = """
#turing_scene_state { display:none !important; }
.turing-studio { width:100%; height:670px; display:block; border:0; border-radius:20px; }
@media(max-width:650px) { .turing-studio { height:790px; } }
"""


def turing_scene_html(root: Path) -> str:
    template = (root / "web" / "turing.html").read_text(encoding="utf8")
    script = (root / "web" / "turing_scene.js").read_text(encoding="utf8")
    vendor = "/gradio_api/file=" + quote((root / "web" / "vendor" / "three.module.js").as_posix(), safe="/:")
    palette = ":root{" + ";".join(f"--{name}:{color}" for name, color in COLORS.items()) + "}"
    template = template.replace("/*PALETTE*/", palette).replace("/*SCENE_SCRIPT*/", script.replace("__THREE_URL__", vendor))
    return '<iframe title="Simulación 3D de la cinta de la máquina de Turing" class="turing-studio" srcdoc="' + escape(template, quote=True) + '"></iframe>'


def simulation_data(cpu_socket: str, mb_socket: str, max_steps: int = 10_000) -> tuple[str, dict]:
    result = SocketTuringMachine().execute(f"{cpu_socket}#{mb_socket}", max_steps)
    labels = {"accepted": "ACEPTA", "rejected": "RECHAZA", "limit": "LÍMITE ALCANZADO", "invalid": "ENTRADA INVÁLIDA"}
    trace = labels[result.outcome] + "\n\n" + "\n".join(result.trace)
    data = {
        "run_id": uuid4().hex,
        "input": result.word, "left": cpu_socket, "right": mb_socket,
        "initial_tape": list(result.initial_tape),
        "frames": [asdict(frame) for frame in result.frames],
        "outcome": result.outcome,
        "message": result.trace[-1] if result.outcome == "limit" else result.trace[0] if result.outcome == "invalid" else "",
    }
    return trace, data


def turing_data_html(data: dict) -> str:
    encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return '<span data-turing="' + escape(encoded, quote=True) + '"></span>'
