from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import product
from time import perf_counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.expert_engine import ExpertEngine


class Automaton:
    transitions = {
        ("INICIO", "elegir_uso"): "USO_ELEGIDO",
        ("USO_ELEGIDO", "definir_presupuesto"): "CONFIGURANDO",
        ("CONFIGURANDO", "seleccionar_componente"): "CONFIGURANDO",
        ("CONFIGURANDO", "completar"): "VALIDACION",
        ("VALIDACION", "validar_ok"): "ACEPTADA",
        ("VALIDACION", "validar_error"): "CONFIGURANDO",
    }

    def run(self, events: list[str]) -> tuple[str, list[str]]:
        state = "INICIO"
        trace = [f"Inicio -> {state}"]
        for event in events:
            next_state = self.transitions.get((state, event))
            if not next_state:
                trace.append(f"{state} --{event}--> ERROR")
                return "ERROR", trace
            trace.append(f"{state} --{event}--> {next_state}")
            state = next_state
        return state, trace


# ---------------------------------------------------------------------------
# Maquina de Turing
# ---------------------------------------------------------------------------
#
# El lenguaje que decide es L = {w#w | w en Sigma*}: la mitad izquierda codifica
# los requisitos del CPU y la derecha las capacidades de la motherboard.
#
#     AM5#AM5        -> ACEPTA
#     AM5#LGA1700    -> RECHAZA
#
# Para un alfabeto fijo con al menos dos simbolos y longitud no acotada,
# L = {w#w} no es libre de contexto. Lo decide incluso un automata linealmente
# acotado. Para el catalogo FINITO de sockets alcanza un automata finito.
# La MT es una modelizacion didactica, no una necesidad del configurador.

BLANK = "_"
# El simbolo de marcado tiene que estar FUERA del alfabeto de entrada:
# Gamma = Sigma + {separador, blanco, marca}. No sirve 'X' porque aparece
# en cadenas reales como 'ATX'.
MARK = "·"


@dataclass(frozen=True)
class Transition:
    """Una entrada de la función de transición: delta(estado, símbolo)."""

    state: str
    write: str
    move: int  # +1 derecha, -1 izquierda


@dataclass(frozen=True, slots=True)
class TapeFrame:
    """Configuración y transición aplicada, con posiciones absolutas en la cinta."""

    step: int
    state: str
    head: int
    previous_state: str | None = None
    read: str | None = None
    write: str | None = None
    write_at: int | None = None
    move: int = 0
    note: str = ""


@dataclass(frozen=True)
class TuringExecution:
    word: str
    initial_tape: tuple[str, ...]
    frames: list[TapeFrame]
    trace: list[str]
    outcome: str  # accepted, rejected, limit o invalid

    @property
    def accepted(self) -> bool:
        return self.outcome == "accepted"


class TuringMachine:
    """Máquina de Turing deterministica de una cinta."""

    def __init__(
        self,
        delta: dict[tuple[str, str], Transition],
        initial: str = "q_lee",
        accept: str = "q_acepta",
        reject: str = "q_rechaza",
    ) -> None:
        self.delta = delta
        self.initial = initial
        self.accept = accept
        self.reject = reject

    @property
    def states(self) -> list[str]:
        found = {self.initial, self.accept, self.reject}
        for (state, _), transition in self.delta.items():
            found.add(state)
            found.add(transition.state)
        return sorted(found)

    @property
    def tape_alphabet(self) -> list[str]:
        found = set()
        for (_, symbol), transition in self.delta.items():
            found.add(symbol)
            found.add(transition.write)
        return sorted(found)

    def run(self, word: str, max_steps: int = 10_000) -> tuple[bool, list[str]]:
        """Ejecuta la máquina y devuelve (acepta, traza paso a paso)."""
        result = self.execute(word, max_steps)
        return result.accepted, result.trace

    def execute(self, word: str, max_steps: int = 10_000) -> TuringExecution:
        """La traza textual y la animación consumen esta misma ejecución.

        Cada cuadro guarda la escritura y el movimiento, sin copiar toda la
        cinta en cada paso. `origin` conserva índices absolutos si crece a la
        izquierda: la vista puede reconstruirla sin interpretar texto.
        """
        tape = [BLANK] + list(word) + [BLANK]
        initial_tape = tuple(tape)
        origin = 0
        head = 1
        state = self.initial
        steps = 0
        trace = [self._snapshot(steps, state, tape, head)]
        frames = [TapeFrame(steps, state, head)]

        while state not in (self.accept, self.reject):
            if steps >= max_steps:
                trace.append(f"Corte: se superaron {max_steps} pasos.")
                return TuringExecution(word, initial_tape, frames, trace, "limit")

            previous_state, read = state, tape[head]
            write_at = head + origin
            transition = self.delta.get((state, tape[head]))
            if transition is None:
                state = self.reject
                trace.append(self._snapshot(steps, state, tape, head, "no hay transición definida"))
                frames.append(TapeFrame(steps, state, head + origin, previous_state,
                                        read=read, note="no hay transición definida"))
                break

            tape[head] = transition.write
            head += transition.move
            state = transition.state
            steps += 1

            if head < 0:
                tape.insert(0, BLANK)
                origin -= 1
                head = 0
            while head >= len(tape):
                tape.append(BLANK)

            trace.append(self._snapshot(steps, state, tape, head))
            frames.append(TapeFrame(steps, state, head + origin, previous_state, read,
                                    transition.write, write_at, transition.move))

        outcome = "accepted" if state == self.accept else "rejected"
        return TuringExecution(word, initial_tape, frames, trace, outcome)

    def _snapshot(self, step: int, state: str, tape: list[str], head: int, note: str = "") -> str:
        left = "".join(tape[:head])
        right = "".join(tape[head + 1:])
        cell = tape[head]
        suffix = f"   <- {note}" if note else ""
        return f"paso {step:>3} | {state:<14} | {left}[{cell}]{right}{suffix}"

    def transitions_table(self) -> list[str]:
        """Función de transición en formato legible, para el informe."""
        rows = []
        for (state, symbol) in sorted(self.delta):
            transition = self.delta[(state, symbol)]
            direction = "R" if transition.move > 0 else "L"
            rows.append(f"delta({state}, {symbol}) = ({transition.state}, {transition.write}, {direction})")
        return rows


def build_equality_tm(alphabet: list[str], separator: str = "#") -> TuringMachine:
    """Construye la MT que decide L = {w#w}.

    Estrategia clasica de ida y vuelta: marcar el primer símbolo pendiente de la
    mitad izquierda y recordarlo en el estado, cruzar el separador, comparar con
    el primer símbolo pendiente de la mitad derecha, marcarlo y volver al extremo
    izquierdo. Acepta cuando ambas mitades quedaron completamente marcadas.
    """
    delta: dict[tuple[str, str], Transition] = {}

    # q_lee: saltear lo ya marcado y tomar el proximo simbolo pendiente.
    delta[("q_lee", MARK)] = Transition("q_lee", MARK, +1)
    for a in alphabet:
        delta[("q_lee", a)] = Transition(f"q_busca_{a}", MARK, +1)

    for a in alphabet:
        # q_busca_a: avanzar por el resto de la mitad izquierda hasta el separador.
        for b in alphabet:
            delta[(f"q_busca_{a}", b)] = Transition(f"q_busca_{a}", b, +1)
        delta[(f"q_busca_{a}", separator)] = Transition(f"q_compara_{a}", separator, +1)

        # q_compara_a: saltear lo ya marcado de la derecha y comparar.
        delta[(f"q_compara_{a}", MARK)] = Transition(f"q_compara_{a}", MARK, +1)
        for b in alphabet:
            if b == a:
                delta[(f"q_compara_{a}", b)] = Transition("q_vuelve", MARK, -1)
            else:
                delta[(f"q_compara_{a}", b)] = Transition("q_rechaza", b, +1)
        # La mitad derecha es mas corta que la izquierda.
        delta[(f"q_compara_{a}", BLANK)] = Transition("q_rechaza", BLANK, +1)

    # q_vuelve: retroceder hasta el extremo izquierdo de la cinta.
    for symbol in [*alphabet, MARK, separator]:
        delta[("q_vuelve", symbol)] = Transition("q_vuelve", symbol, -1)
    delta[("q_vuelve", BLANK)] = Transition("q_lee", BLANK, +1)

    # Izquierda completamente marcada: verificar que la derecha tambien lo este.
    delta[("q_lee", separator)] = Transition("q_verifica", separator, +1)
    delta[("q_verifica", MARK)] = Transition("q_verifica", MARK, +1)
    delta[("q_verifica", BLANK)] = Transition("q_acepta", BLANK, -1)
    for a in alphabet:
        # Quedaron simbolos sin marcar: la mitad derecha es mas larga.
        delta[("q_verifica", a)] = Transition("q_rechaza", a, +1)

    return TuringMachine(delta)


class SocketTuringMachine:
    """Decide si el socket del CPU y el de la motherboard son el mismo.

    La entrada se codifica como `socket_cpu#socket_motherboard`. El alfabeto se
    deriva de la propia entrada, así que también sirve para cadenas más ricas
    como `AM5,DDR5,ATX#AM5,DDR5,ATX`.
    """

    separator = "#"

    def run(self, tape: str) -> tuple[bool, list[str]]:
        result = self.execute(tape)
        return result.accepted, result.trace

    def execute(self, tape: str, max_steps: int = 10_000) -> TuringExecution:
        if MARK in tape or BLANK in tape:
            return TuringExecution(tape, (), [], [f"Entrada inválida: '{MARK}' y '{BLANK}' son símbolos reservados de la cinta."], "invalid")
        if tape.count(self.separator) != 1:
            return TuringExecution(tape, (), [], [f"Entrada inválida: se requiere exactamente un separador '{self.separator}'."], "invalid")

        alphabet = sorted({symbol for symbol in tape if symbol != self.separator})
        machine = build_equality_tm(alphabet, self.separator)
        result = machine.execute(tape, max_steps)

        header = [
            f"L = {{w{self.separator}w}}  con Sigma = {{{', '.join(alphabet)}}}",
            f"Estados: {len(machine.states)}   Transiciones: {len(machine.delta)}",
            f"Entrada: {tape}",
            "",
        ]
        return replace(result, trace=header + result.trace)


def run_complexity_experiment(
    engine: "ExpertEngine",
    use_case: str,
    budget: int,
    max_per_category: int,
    brute_force_limit: int = 400_000,
) -> list[dict[str, object]]:
    """Mide el efecto de la poda sobre el espacio de búsqueda.

    Para cada tamaño de catálogo compara dos formas de resolver el mismo problema:

    - **sin poda**: enumerar el producto cartesiano completo y filtrar al final;
    - **con poda**: backtracking que abandona una rama apenas viola una regla o
      no entra en el presupuesto.

    Compara cantidad de soluciones y mejor objetivo, incluidas penalizaciones.
    Igualar solo las cantidades no demuestra conservar el óptimo. La enumeración
    completa se saltea cuando supera `brute_force_limit` combinaciones, porque
    crece como n^8 para ocho categorías fijas y bloquearia la interfaz.
    """
    from src.expert_engine import CATEGORIES

    rows: list[dict[str, object]] = []
    for size in range(1, max_per_category + 1):
        pools = {category: engine.components[category][:size] for category in CATEGORIES}
        total_combinations = 1
        for pool in pools.values():
            total_combinations *= len(pool)

        start = perf_counter()
        best_pruned = None
        def evaluate(selection, _cost):
            nonlocal best_pruned
            value = engine.objective(selection, use_case)
            best_pruned = value if best_pruned is None else max(best_pruned, value)
        stats = engine.search_configurations(pools, budget, evaluate)
        ms_con_poda = round((perf_counter() - start) * 1000, 2)

        if total_combinations <= brute_force_limit:
            start = perf_counter()
            valid_brute = 0
            best_brute = None
            for combo in product(*(pools[category] for category in CATEGORIES)):
                selection = {category: item["id"] for category, item in zip(CATEGORIES, combo)}
                if (budget <= 0 or engine.total_cost(selection) <= budget) and engine.is_compatible(selection, use_prolog=False):
                    valid_brute += 1
                    value = engine.objective(selection, use_case)
                    best_brute = value if best_brute is None else max(best_brute, value)
            ms_sin_poda: object = round((perf_counter() - start) * 1000, 2)
            coinciden = "si" if valid_brute == stats["completas"] and best_brute == best_pruned else "NO"
            ahorro = f"{ms_sin_poda / ms_con_poda:.0f}x" if ms_con_poda else "-"
        else:
            ms_sin_poda = "no medido"
            best_brute = "no medido"
            coinciden = "-"
            ahorro = "-"

        rows.append(
            {
                "por_categoria": size,
                "combinaciones": total_combinations,
                "validas": stats["completas"],
                "nodos_con_poda": stats["nodos"],
                "podados_reglas": stats["podados_reglas"],
                "podados_presupuesto": stats["podados_presupuesto"],
                "ms_con_poda": ms_con_poda,
                "ms_sin_poda": ms_sin_poda,
                "ahorro": ahorro,
                "objetivo_con_poda": best_pruned,
                "objetivo_sin_poda": best_brute,
                "mismo_resultado": coinciden,
            }
        )
    return rows
