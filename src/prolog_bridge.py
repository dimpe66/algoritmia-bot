from __future__ import annotations

from pathlib import Path
from typing import Any

from src.expert_engine import ExpertEngine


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

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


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
