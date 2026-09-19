from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Any

from src.expert_engine import USE_ATOMS, USE_PROFILES, ExpertEngine


def ensure_swipl_on_path() -> str | None:
    """Deja `swipl` accesible para PySwip y devuelve la carpeta usada.

    En Windows el instalador agrega SWI-Prolog al PATH del sistema, pero las
    consolas que ya estaban abiertas siguen con el PATH viejo y PySwip falla con
    un error poco descriptivo. Buscarlo en las ubicaciones habituales evita tener
    que reiniciar la terminal.
    """
    if shutil.which("swipl"):
        return None
    if not sys.platform.startswith("win"):
        return None

    candidates = [
        Path(r"C:\Program Files\swipl\bin"),
        Path(r"C:\Program Files (x86)\swipl\bin"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "swipl" / "bin",
    ]
    for folder in candidates:
        if (folder / "swipl.exe").exists():
            os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ.get('PATH', '')}"
            os.environ.setdefault("SWI_HOME_DIR", str(folder.parent))
            return str(folder)
    return None


def atom(value: Any) -> str:
    text = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{text}'"


def atom_list(values: list[Any]) -> str:
    return "[" + ", ".join(atom(value) for value in values) + "]"


def export_facts(engine: ExpertEngine, output_path: str | Path = "prolog/generated_facts.pl") -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = ["% Hechos generados automaticamente desde data/components.json", ""]

    for item in engine.components["cpu"]:
        lines.append(
            f"cpu({atom(item['id'])}, {atom(item['brand'])}, {atom(item['model'])}, {atom(item['socket'])}, "
            f"{item['cores']}, {item['threads']}, {item['tdp']}, {item['score']}, {item['price']})."
        )
    for item in engine.components["motherboard"]:
        lines.append(
            f"motherboard({atom(item['id'])}, {atom(item['brand'])}, {atom(item['model'])}, {atom(item['socket'])}, "
            f"{atom(item['ram_type'])}, {item['max_ram_gb']}, {atom(item['form_factor'])}, {atom_list(item['storage_interfaces'])})."
        )
    for item in engine.components["ram"]:
        lines.append(
            f"ram({atom(item['id'])}, {atom(item['brand'])}, {atom(item['model'])}, {atom(item['ram_type'])}, "
            f"{item['capacity_gb']}, {item['price']})."
        )
    for item in engine.components["gpu"]:
        lines.append(
            f"gpu({atom(item['id'])}, {atom(item['model'])}, {item['vram_gb']}, {item['score']}, "
            f"{item['tdp']}, {item['length_mm']}, {atom(item['power_connector'])})."
        )
    for item in engine.components["storage"]:
        lines.append(
            f"storage({atom(item['id'])}, {atom(item['model'])}, {atom(item['storage_type'])}, "
            f"{atom(item['interface'])}, {item['price']})."
        )
    for item in engine.components["psu"]:
        lines.append(
            f"psu({atom(item['id'])}, {atom(item['brand'])}, {atom(item['model'])}, {item['wattage']}, "
            f"{atom(item['form_factor'])}, {atom_list(item['gpu_connectors'])})."
        )
    for item in engine.components["case"]:
        lines.append(
            f"case({atom(item['id'])}, {atom(item['brand'])}, {atom(item['model'])}, "
            f"{atom_list(item['supported_motherboards'])}, {item['max_gpu_length_mm']}, "
            f"{item['max_cooler_height_mm']}, {atom_list(item['psu_form_factors'])})."
        )
    for item in engine.components["cooler"]:
        lines.append(
            f"cooler({atom(item['id'])}, {atom(item['brand'])}, {atom(item['model'])}, "
            f"{atom_list(item['supported_sockets'])}, {item['max_tdp']}, {item['height_mm']})."
        )

    # Hechos auxiliares: la adecuacion necesita el score de productividad del CPU
    # y la capacidad del storage, que no entran en cpu/9 ni en storage/5. Van
    # aparte para no cambiar aridades y romper todas las reglas existentes.
    lines.append("")
    for item in engine.components["cpu"]:
        lines.append(
            f"cpu_scores({atom(item['id'])}, {item['gaming_score']}, {item['productivity_score']})."
        )
    for item in engine.components["storage"]:
        lines.append(f"storage_capacidad({atom(item['id'])}, {item['capacity_gb']}).")
    for item in engine.components["gpu"]:
        lines.append(f"gpu_vram({atom(item['id'])}, {item['vram_gb']}).")

    # Los perfiles de uso son datos, igual que los componentes: se generan desde
    # Python y las reglas que los usan viven en knowledge_base.pl.
    lines.append("")
    lines.append("% perfil_uso(Uso, CpuMinimo, GpuMinimo, RamMinimaGB, StorageMinimoGB).")
    for name, profile in USE_PROFILES.items():
        lines.append(
            f"perfil_uso({USE_ATOMS[name]}, {profile['cpu']}, {profile['gpu']}, "
            f"{profile['ram']}, {profile['storage']})."
        )

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


# Aridad de cada predicado de hechos, para poder retractarlos antes de recargar.
FACT_ARITIES = {
    "cpu_scores": 3,
    "storage_capacidad": 2,
    "gpu_vram": 2,
    "perfil_uso": 5,
    "cpu": 9,
    "motherboard": 8,
    "ram": 6,
    "gpu": 7,
    "storage": 5,
    "psu": 6,
    "case": 7,
    "cooler": 6,
}


class PrologBridge:
    def __init__(
        self,
        engine: ExpertEngine,
        rules_path: str | Path = "prolog/knowledge_base.pl",
        facts_path: str | Path = "prolog/generated_facts.pl",
    ) -> None:
        self.engine = engine
        self.rules_path = Path(rules_path)
        self.facts_path = Path(facts_path)
        self.prolog = None
        self.available = False
        self.error = ""

    def connect(self) -> bool:
        try:
            ensure_swipl_on_path()
            from pyswip import Prolog

            export_facts(self.engine, self.facts_path)
            self.prolog = Prolog()
            self.prolog.consult(str(self.rules_path.resolve()))
            self.prolog.consult(str(self.facts_path.resolve()))
            self.available = True
            return True
        except Exception as exc:
            self.error = str(exc)
            self.available = False
            return False

    def refresh_facts(self) -> bool:
        """Regenera los hechos desde el JSON y los vuelve a cargar.

        Sin esto, editar la base de componentes desde la interfaz deja a Prolog
        razonando con datos viejos. Hay que retractar primero: un `consult` sobre
        predicados dinamicos agrega hechos en lugar de reemplazarlos.
        """
        if not self.available or self.prolog is None:
            return False
        try:
            for name, arity in FACT_ARITIES.items():
                arguments = ", ".join("_" for _ in range(arity))
                list(self.prolog.query(f"retractall({name}({arguments}))"))
            export_facts(self.engine, self.facts_path)
            self.prolog.consult(str(self.facts_path.resolve()))
            return True
        except Exception as exc:
            self.error = str(exc)
            return False

    def query(self, expression: str) -> list[dict[str, Any]]:
        if not self.available or self.prolog is None:
            raise RuntimeError("Prolog no esta disponible. Instala SWI-Prolog y verifica PySwip.")
        return list(self.prolog.query(expression))


if __name__ == "__main__":
    engine = ExpertEngine(Path("data/components.json"))
    facts_path = export_facts(engine)
    bridge = PrologBridge(engine)
    if bridge.connect():
        print(f"Prolog disponible. Hechos exportados en {facts_path}.")
        print(bridge.query("compatible_cpu_mb('ryzen_7_7700', MB).")[:5])
    else:
        print(f"Hechos exportados en {facts_path}.")
        print("PySwip/SWI-Prolog no disponible en este entorno:")
        print(bridge.error)
