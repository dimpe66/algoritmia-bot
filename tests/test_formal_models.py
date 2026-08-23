from src.formal_models import MARK, Automaton, SocketTuringMachine, build_equality_tm


def accepts(word: str) -> bool:
    accepted, _ = SocketTuringMachine().run(word)
    return accepted


# --- L = {w#w} ---------------------------------------------------------------

def test_accepts_matching_sockets():
    assert accepts("AM5#AM5")
    assert accepts("LGA1700#LGA1700")


def test_rejects_different_sockets():
    assert not accepts("AM5#LGA1700")
    assert not accepts("LGA1700#AM5")


def test_rejects_when_one_half_is_a_prefix_of_the_other():
    """Los casos que un simple `startswith` dejaria pasar."""
    assert not accepts("AM5#AM55")
    assert not accepts("AM55#AM5")


def test_accepts_the_empty_word():
    assert accepts("#")


def test_rejects_input_without_separator():
    assert not accepts("AM5")


def test_works_with_richer_encodings():
    assert accepts("AM5,DDR5,ATX#AM5,DDR5,ATX")
    assert not accepts("AM5,DDR5,ATX#AM5,DDR4,ATX")


# --- Es una MT de verdad, no un split -----------------------------------------

def test_machine_has_an_explicit_transition_function():
    machine = build_equality_tm(["a", "b"])

    assert machine.delta
    assert ("q_lee", "a") in machine.delta
    assert "q_acepta" in machine.states
    assert "q_rechaza" in machine.states
    assert all(line.startswith("delta(") for line in machine.transitions_table())


def test_trace_shows_the_head_moving_over_the_tape():
    _, trace = SocketTuringMachine().run("AM5#AM5")

    steps = [line for line in trace if line.startswith("paso ")]
    assert len(steps) > 10, "la traza tiene que mostrar el recorrido paso a paso"
    assert any("[" in line for line in steps)


def test_marks_are_written_on_the_tape():
    _, trace = SocketTuringMachine().run("AM5#AM5")

    assert any(MARK in line for line in trace)


# --- Automata del proceso -----------------------------------------------------

def test_automaton_reaches_the_accepting_state():
    state, _ = Automaton().run(
        ["elegir_uso", "definir_presupuesto", "seleccionar_componente", "completar", "validar_ok"]
    )

    assert state == "ACEPTADA"


def test_automaton_rejects_an_impossible_event_order():
    state, _ = Automaton().run(["definir_presupuesto"])

    assert state == "ERROR"
