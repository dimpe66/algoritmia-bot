import json
from html import unescape

import pytest

from src.turing_ui import simulation_data, turing_data_html


@pytest.mark.parametrize('left,right,outcome', [('AM5','AM5','accepted'),('AM5','LGA1700','rejected'),('','','accepted'),('A_','A_','invalid')])
def test_text_and_visualization_report_the_same_execution(left,right,outcome):
    text, data = simulation_data(left,right)
    assert data['outcome'] == outcome
    assert data['input'] == left+'#'+right
    if outcome == 'invalid':
        assert not data['frames'] and 'ENTRADA INVÁLIDA' in text
    else:
        assert data['initial_tape'] == ['_',*list(left+'#'+right),'_']
        final = data['frames'][-1]
        assert final['state'] in text
        assert (final['state']=='q_acepta') == (outcome=='accepted')


def test_visual_step_limit_is_not_labeled_as_rejection():
    text, data = simulation_data('AAAA','AAAA',max_steps=3)
    assert text.startswith('LÍMITE ALCANZADO')
    assert data['outcome']=='limit'
    assert data['frames'][-1]['step']==3
    assert data['message'].startswith('Corte:')


def test_input_symbols_are_transported_without_parsing_or_interpreting_markup():
    symbols='<"[|&😀'
    _, data = simulation_data(symbols,symbols)
    markup = turing_data_html(data)
    assert '<"[|' not in markup
    encoded = markup.split('data-turing="',1)[1].split('"',1)[0]
    decoded = json.loads(unescape(encoded))
    assert decoded==data
    assert decoded['left']==symbols
    assert decoded['outcome']=='accepted'
