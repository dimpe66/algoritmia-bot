"""Verifica controles 3D, tarjetas flotantes y validación del presupuesto."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from capture_report import BUILD

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'.artifacts'
OUTPUT.mkdir(exist_ok=True)
URL=os.environ.get('APP_URL','http://127.0.0.1:7861')


def snapshot(page):
    return json.loads(page.locator('#scene_state [data-build]').get_attribute('data-build'))


def complete_build(page):
    expect(page.locator('.option-card').first).to_be_visible(timeout=60000)
    for index,(category,component_id) in enumerate(BUILD.items()):
        expect(page.locator(f'[data-stage="{category}"]')).to_have_attribute('aria-current','step')
        page.locator(f'[data-component="{component_id}"]').click()
        page.wait_for_function('([cat,id])=>JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components[cat]?.id===id',arg=[category,component_id])
        if index<len(BUILD)-1:page.locator('#guided_next').click()


def select_scene_piece(frame):
    canvas=frame.locator('canvas')
    bounds=canvas.bounding_box()
    for x,y in [(.48,.55),(.5,.6),(.43,.55),(.54,.52),(.4,.45),(.6,.63)]:
        canvas.click(position={'x':bounds['width']*x,'y':bounds['height']*y})
        category=frame.locator('#studio').get_attribute('data-inspected')
        if category and category!='cooler':
            expect(frame.locator('#part-label')).to_be_visible()
            return category
    raise AssertionError('No se pudo identificar una pieza mediante raycasting real.')


def settle(frame):
    frame.locator('canvas').evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')


with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--enable-unsafe-swiftshader'],channel=os.environ.get('PLAYWRIGHT_CHANNEL'))
    page=browser.new_page(viewport={'width':1440,'height':1100},reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    try:
        page.goto(URL)
        complete_build(page)
        frame=page.frame_locator('iframe.pc-studio')
        studio=frame.locator('#studio')
        expect(studio).to_have_attribute('data-selected-count','8')
        expect(frame.locator('.live')).to_have_count(0)
        assert 'Modelo 3D de la configuración.' not in page.locator('body').inner_text()
        expect(frame.locator('#power svg')).to_be_visible()
        expect(frame.locator('#part-label')).not_to_be_visible()
        expect(frame.locator('#explode span')).to_have_text('Expandir')
        frame.locator('#explode').click()
        expect(frame.locator('#explode span')).to_have_text('Contraer')
        frame.locator('#explode').click()
        frame.locator('#home').click()
        settle(frame)
        off=frame.locator('canvas').screenshot(path=str(OUTPUT/'pc-apagada.png'))
        frame.locator('#power').click()
        expect(studio).to_have_attribute('data-powered','true')
        expect(frame.locator('#power svg')).to_be_visible()
        expect(frame.locator('#power span')).to_have_text('Apagar')
        settle(frame)
        on=frame.locator('canvas').screenshot(path=str(OUTPUT/'pc-encendida.png'))
        assert off!=on,'Encender no cambió la representación 3D'
        before=snapshot(page)['components']
        category=select_scene_piece(frame)
        expect(frame.locator('#part-model')).to_have_text(before[category]['model'])
        expect(page.locator('[data-stage="cooler"]')).to_have_attribute('aria-current','step')
        frame.locator('#part-open').click()
        expect(page.locator(f'[data-stage="{category}"]')).to_have_attribute('aria-current','step')
        # El encabezado y el iframe se actualizan por separado. Esperar a que
        # la escena aplique la categoría antes de inspeccionar otra pieza.
        expect(studio).to_have_attribute('data-category',category)
        assert snapshot(page)['components']==before
        expect(frame.locator('#part-label')).not_to_be_visible()
        expect(studio).to_have_attribute('data-powered','true')
        select_scene_piece(frame)
        frame.locator('#part-close').click()
        expect(frame.locator('#part-label')).not_to_be_visible()
        select_scene_piece(frame)
        page.locator('.studio-intro h1').click()
        expect(frame.locator('#part-label')).not_to_be_visible()
        page.wait_for_timeout(300)
        expect(frame.locator('#part-label')).not_to_be_visible()
        select_scene_piece(frame)
        frame.locator('canvas').click(position={'x':20,'y':25})
        expect(frame.locator('#part-label')).not_to_be_visible()
        select_scene_piece(frame)
        frame.locator('#part-open').focus()
        page.keyboard.press('Escape')
        expect(frame.locator('#part-label')).not_to_be_visible()
        page.get_by_label('$ Mínimo (USD)',exact=True).fill('1600')
        page.get_by_label('$ Mínimo (USD)',exact=True).press('Tab')
        expect(page.locator('[data-budget-error]')).to_contain_text('mínimo')
        expect(page.get_by_label('$ Mínimo (USD)',exact=True)).to_have_attribute('aria-invalid','true')
        expect(page.locator('#guided_auto')).to_be_disabled()
        page.locator('[data-stage="cooler"]').click()
        expect(page.locator('#guided_next')).to_be_disabled()
        page.get_by_label('Experto · todos los datos',exact=True).check()
        expect(page.get_by_role('button',name='Armar automáticamente',exact=True)).to_be_disabled()
        assert snapshot(page)['components']==before
        page.get_by_label('$ Mínimo (USD)',exact=True).fill('1500')
        page.get_by_label('$ Mínimo (USD)',exact=True).press('Tab')
        expect(page.locator('[data-budget-error]')).to_have_count(0)
        expect(page.get_by_role('button',name='Armar automáticamente',exact=True)).to_be_enabled()
        page.get_by_label('Básico · guiado 3D',exact=True).check()
        expect(page.locator('#guided_next')).to_be_enabled()
        page.get_by_label('$ Mínimo (USD)',exact=True).fill('900')
        page.get_by_label('$ Mínimo (USD)',exact=True).press('Tab')
        page.get_by_label('$ Máximo (USD)',exact=True).fill('0')
        page.get_by_label('$ Máximo (USD)',exact=True).press('Tab')
        expect(page.locator('#guided_auto')).to_be_enabled()
        expect(page.locator('[data-budget-error]')).to_have_count(0)
        expect(page.locator('.guided-summary')).to_contain_text('SIN TOPE')
        phone=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
        phone.on('pageerror',lambda error:errors.append(str(error)))
        phone.goto(URL)
        complete_build(phone)
        mf=phone.frame_locator('iframe.pc-studio')
        expect(mf.locator('#power')).to_be_visible()
        assert mf.locator('#power').evaluate('el=>{const r=el.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight;}')
        expect(mf.locator('#power svg')).to_be_visible()
        mf.locator('#power').click()
        expect(mf.locator('#studio')).to_have_attribute('data-powered','true')
        category=select_scene_piece(mf)
        mf.locator('#part-open').click()
        expect(phone.locator(f'[data-stage="{category}"]')).to_have_attribute('aria-current','step')
        expect(phone.locator('#guided_header')).to_be_in_viewport()
        mf.locator('#studio').screenshot(path=str(OUTPUT/'controles-pc-movil.png'))
        assert not errors,errors
        print('OK: SVG visibles, Expandir/Contraer, encendido con diferencia visual, raycasting real, tarjeta abre categoría y se cierra con fondo/X/Escape/otra zona, presupuesto invertido/equal/sin tope, selección conservada y controles móviles. Sin errores JavaScript.')
    except Exception:
        page.screenshot(path=str(OUTPUT/'scene-ux-error.png'),full_page=True)
        print('Errores JavaScript:',errors)
        raise
    finally:
        browser.close()
