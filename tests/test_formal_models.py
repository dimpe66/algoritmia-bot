import pytest

from src.formal_models import MARK, Automaton, SocketTuringMachine, TuringMachine, Transition, build_equality_tm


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


@pytest.mark.parametrize('word', ['AM5#AM5', 'AM5#LGA1700', 'AM5#AM55', '#', '[X]|#[X]|', '😀#😀'])
def test_animation_frames_replay_the_actual_transition_function(word):
    result = SocketTuringMachine().execute(word)
    machine = build_equality_tm(sorted(set(word) - {'#'}))
    tape = dict(enumerate(result.initial_tape))
    previous = result.frames[0]
    assert previous.state == machine.initial and previous.head == 1
    for frame in result.frames[1:]:
        symbol = tape.get(previous.head, '_')
        transition = machine.delta[(previous.state, symbol)]
        assert frame.previous_state == previous.state
        assert frame.read == symbol
        assert frame.write_at == previous.head
        assert (frame.state, frame.write, frame.move) == (transition.state, transition.write, transition.move)
        assert frame.head == previous.head + transition.move
        assert frame.step == previous.step + 1
        tape[frame.write_at] = frame.write
        previous = frame
    assert result.accepted == (result.frames[-1].state == machine.accept)
    # Preserve the public textual API used by the report and existing callers.
    assert SocketTuringMachine().run(word) == (result.accepted, result.trace)


def test_step_limit_is_reported_separately_from_rejection():
    result = SocketTuringMachine().execute('AAAA#AAAA', max_steps=3)
    assert result.outcome == 'limit'
    assert not result.accepted
    assert len(result.frames) == 4
    assert result.frames[-1].step == 3
    assert result.frames[-1].state not in ('q_acepta','q_rechaza')
    assert result.trace[-1].startswith('Corte:')


def test_undefined_transition_rejects_without_fabricating_a_write_or_move():
    result = TuringMachine({}).execute('A')
    initial, final = result.frames
    assert result.outcome == 'rejected'
    assert final.state == 'q_rechaza'
    assert final.step == initial.step and final.head == initial.head
    assert final.write_at is None and final.write is None and final.move == 0
    assert final.note


def test_tape_growth_to_the_left_preserves_absolute_positions():
    machine = TuringMachine({
        ('q_lee','A'):Transition('q_left','A',-1),
        ('q_left','_'):Transition('q_acepta','_',-1),
    })
    result = machine.execute('A')
    assert result.accepted
    assert [frame.head for frame in result.frames] == [1,0,-1]
    assert [frame.write_at for frame in result.frames[1:]] == [1,0]


# --- Automata del proceso -----------------------------------------------------

def test_automaton_reaches_the_accepting_state():
    state, _ = Automaton().run(
        ["elegir_uso", "definir_presupuesto", "seleccionar_componente", "completar", "validar_ok"]
    )

    assert state == "ACEPTADA"


def test_automaton_rejects_an_impossible_event_order():
    state, _ = Automaton().run(["definir_presupuesto"])

    assert state == "ERROR"
