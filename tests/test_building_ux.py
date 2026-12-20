from pathlib import Path

import pytest

from src.building_ux import budget_alternatives, component_advice, edit_build_selection
from src.build_report import create_build_report
from src.expert_engine import ExpertEngine, USE_PROFILES, budget_range_error

ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture
def subject():
    return ExpertEngine(ROOT/'data/components.json')


@pytest.fixture
def selection():
    return dict(cpu='ryzen_7_7700',motherboard='msi_b650',ram='kingston_16_ddr5',gpu='rtx_4060',storage='kingston_nv2_1tb',psu='corsair_650w',case='nzxt_h5_flow',cooler='hyper_212')


@pytest.mark.parametrize('category',['cpu','gpu','ram','storage'])
def test_decision_indicators_agree_with_profile_thresholds(subject,category):
    for use,profile in USE_PROFILES.items():
        for item in subject.components[category]:
            level,label,reason=component_advice(subject,category,item,{},use)
            assert label and reason
            if category=='gpu' and not profile['gpu']:
                assert level==0
                continue
            detailed=subject.adequacy({category:item['id']},use)
            matching=[check for check in detailed if category!='gpu' or 'GPU' in check.message]
            assert matching
            assert (level>=3)==matching[0].ok


def test_budget_suggestions_reduce_cost_and_preserve_compatibility(subject,selection):
    assert subject.is_compatible(selection)
    suggestions=budget_alternatives(subject,selection,500,'Gaming')
    assert suggestions
    assert len({s['category'] for s in suggestions})==len(suggestions)
    for s in suggestions:
        candidate={**selection,s['category']:s['component_id']}
        assert subject.is_compatible(candidate)
        assert subject.total_cost(selection)-subject.total_cost(candidate)==s['saving']
        assert s['penalty']==subject.adequacy_penalty(candidate,'Gaming')-subject.adequacy_penalty(selection,'Gaming')


def test_no_budget_suggestions_unless_over_limit(subject,selection):
    assert budget_alternatives(subject,selection,0,'Gaming')==[]
    assert budget_alternatives(subject,selection,9999,'Gaming')==[]


def test_build_pdf_and_summary_are_snapshot_of_selection(subject,selection,tmp_path):
    html,path=create_build_report(subject,selection,'Gaming',0,1500,tmp_path)
    assert path.parent==tmp_path
    assert path.read_bytes().startswith(b'%PDF')
    assert 'Descargar resumen PDF' in html
    for category,item in subject.selected_components(selection).items():
        assert item['model'] in html
    # A later edit creates another file rather than overwriting a downloaded report.
    original=path.read_bytes()
    modified={**selection,'gpu':'rtx_4070_super'}
    _,next_path=create_build_report(subject,modified,'Gaming',0,1500,tmp_path)
    assert path!=next_path
    assert path.read_bytes()==original


def test_incomplete_pc_cannot_be_reported_as_a_complete_build(subject,tmp_path):
    with pytest.raises(ValueError,match='ocho'):
        create_build_report(subject,{'cpu':'ryzen_7_7700'},'Gaming',0,1500,tmp_path)


@pytest.mark.parametrize('low,high', [(0,0),(900,0),(0,1500),(900,1500),(1500,1500)])
def test_budget_range_allows_equality_and_unlimited_maximum(low,high):
    assert budget_range_error(low,high)==''


@pytest.mark.parametrize('low,high', [(1501,1500),(900,50),(-1,1000),(0,-1),(float('nan'),1000),(0,float('inf'))])
def test_budget_range_rejects_inverted_or_invalid_limits(low,high):
    assert budget_range_error(low,high)


def test_invalid_budget_does_not_generate_a_build_pdf(subject,selection,tmp_path):
    with pytest.raises(ValueError,match='mínimo'):
        create_build_report(subject,selection,'Gaming',1501,1500,tmp_path)
    assert not list(tmp_path.iterdir())


def test_removing_component_preserves_other_pieces_and_updates_cost(subject,selection):
    original = dict(selection)
    updated = edit_build_selection(selection, 'remove', 'gpu')
    assert selection == original
    assert updated['gpu'] is None
    assert {cat:value for cat,value in updated.items() if cat != 'gpu'} == {cat:value for cat,value in original.items() if cat != 'gpu'}
    assert subject.total_cost(original) - subject.total_cost(updated) == subject.by_id('gpu', original['gpu'])['price']
    assert subject.missing_categories(updated) == ['gpu']
    assert subject.is_compatible(updated)


def test_changing_platform_starts_over_without_inherited_constraints(subject,selection):
    # A selected AM5 motherboard otherwise prevents selecting an Intel CPU.
    assert not any(cpu['brand'] == 'Intel' for cpu in subject.compatible_options('cpu', selection))
    updated = edit_build_selection(selection, 'platform')
    assert all(updated[cat] is None for cat in selection)
    assert subject.total_cost(updated) == 0
    assert all(selection.values())
    options = subject.compatible_options('cpu', updated)
    assert {'AMD','Intel'} <= {cpu['brand'] for cpu in options}
    intel = next(cpu for cpu in options if cpu['brand'] == 'Intel')
    updated['cpu'] = intel['id']
    boards = subject.compatible_options('motherboard', updated)
    assert boards
    assert all(board['socket'] == intel['socket'] for board in boards)


def test_reset_clears_all_categories_and_cost(subject,selection):
    updated = edit_build_selection(selection, 'reset')
    assert len(subject.missing_categories(updated)) == 8
    assert subject.total_cost(updated) == 0
    assert all(selection.values())


def test_platform_reset_removes_case_and_storage_that_block_am5_motherboards(subject):
    sata = next(item for item in subject.components['storage'] if item['interface']=='SATA')
    # mATX/ITX case excludes the ATX AM5 boards; the ITX AM5 board only accepts NVMe.
    previous = dict(cpu='ryzen_7_7700', case='cooler_master_q300l', storage=sata['id'])
    assert subject.compatible_options('motherboard', previous) == []
    updated = edit_build_selection(previous, 'platform')
    updated['cpu'] = 'ryzen_7_7700'
    boards = subject.compatible_options('motherboard', updated)
    assert boards
    assert all(board['socket']=='AM5' for board in boards)
    assert {'msi_b650','asus_b650m_itx'} <= {board['id'] for board in boards}


@pytest.mark.parametrize('action,category', [('unknown',None),('remove','unknown'),('remove',None)])
def test_edit_rejects_unknown_action_or_category(selection,action,category):
    with pytest.raises(ValueError):
        edit_build_selection(selection, action, category)
