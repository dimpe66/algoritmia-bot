"""Verificación de la cinta 3D y su correspondencia con la ejecución del backend."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / '.artifacts'
OUTPUT.mkdir(exist_ok=True)
URL = os.environ.get('APP_URL', 'http://127.0.0.1:7861')


def payload(page):
    return json.loads(page.locator('#turing_scene_state [data-turing]').get_attribute('data-turing'))


def simulate(page, frame, left, right):
    previous = frame.locator('#turing-lab').get_attribute('data-run')
    page.get_by_label('Socket del CPU', exact=True).fill(left)
    page.get_by_label('Socket de la motherboard', exact=True).fill(right)
    page.get_by_role('button', name='Simular Máquina de Turing', exact=True).click()
    expect(frame.locator('#turing-lab')).not_to_have_attribute('data-run', previous, timeout=30000)
    return payload(page)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--enable-unsafe-swiftshader'], channel=os.environ.get('PLAYWRIGHT_CHANNEL'))
    page = browser.new_page(viewport={'width':1440,'height':1100}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    try:
        page.goto(URL)
        page.get_by_role('tab', name='Teoría funcional', exact=True).click()
        page.locator('iframe.turing-studio').scroll_into_view_if_needed()
        frame = page.frame_locator('iframe.turing-studio')
        lab = frame.locator('#turing-lab')
        expect(frame.locator('canvas')).to_be_visible(timeout=30000)
        instance = frame.locator('body').evaluate('() => window.__turingSceneInstance')
        expect(frame.locator('#play')).to_be_disabled()
        data = simulate(page, frame, 'AM5', 'AM5')
        expect(lab).to_have_attribute('data-frame', '0')
        expect(lab).to_have_attribute('data-state', 'q_lee')
        expect(lab).to_have_attribute('data-playing', 'false')
        frame.locator('#next').click()
        expect(lab).to_have_attribute('data-frame', '1')
        expect(lab).to_have_attribute('data-head', str(data['frames'][1]['head']))
        expect(frame.locator('#read')).to_have_text('M')
        expect(frame.locator('#delta')).to_contain_text('δ(q_lee, A)')
        frame.locator('#turing-lab').screenshot(path=str(OUTPUT/'turing-3d-paso.png'))
        frame.locator('#prev').click()
        expect(lab).to_have_attribute('data-frame','0')
        expect(frame.locator('#read')).to_have_text('A')
        frame.locator('#timeline').focus()
        frame.locator('#timeline').press('End')
        expect(lab).to_have_attribute('data-state','q_acepta')
        expect(lab).to_have_attribute('data-outcome','accepted')
        frame.locator('#turing-lab').screenshot(path=str(OUTPUT/'turing-3d-acepta.png'))
        page.get_by_text('Ver traza textual de la cinta',exact=True).click()
        assert page.get_by_label('Traza de la cinta',exact=True).input_value().startswith('ACEPTA')
        page.get_by_text('Ver traza textual de la cinta',exact=True).click()
        simulate(page, frame, 'AM5', 'AM5')
        expect(lab).to_have_attribute('data-frame','0')
        simulate(page, frame, 'AM5', 'LGA1700')
        frame.locator('#end').click()
        expect(lab).to_have_attribute('data-state','q_rechaza')
        expect(lab).to_have_attribute('data-outcome','rejected')
        frame.locator('#turing-lab').screenshot(path=str(OUTPUT/'turing-3d-rechaza.png'))
        simulate(page, frame, '','')
        frame.locator('#end').click()
        expect(lab).to_have_attribute('data-outcome','accepted')
        simulate(page, frame, '<[😀&', '<[😀&')
        frame.locator('#end').click()
        expect(lab).to_have_attribute('data-outcome','accepted')
        simulate(page, frame, 'A_', 'A_')
        expect(lab).to_have_attribute('data-outcome','invalid')
        expect(frame.locator('#play')).to_be_disabled()
        simulate(page, frame, 'A'*80, 'A'*80)
        frame.locator('#end').click()
        expect(lab).to_have_attribute('data-outcome','limit')
        assert lab.get_attribute('data-state') not in ('q_acepta','q_rechaza')
        expect(frame.locator('#lab-note')).to_contain_text('10000 pasos')
        page.emulate_media(reduced_motion='no-preference')
        simulate(page, frame, 'AAAA','AAAA')
        # Simular desplaza la página hacia el formulario. La reproducción se
        # pausa fuera de pantalla, y select_option no desplaza hasta el control.
        page.locator('iframe.turing-studio').scroll_into_view_if_needed()
        frame.locator('#speed').select_option('4')
        expect(lab).to_have_attribute('data-playing','true')
        page.wait_for_function('document.querySelector("iframe.turing-studio").contentDocument.querySelector("#turing-lab").dataset.frame!=="0"')
        frame.locator('#play').click()
        expect(lab).to_have_attribute('data-playing','false')
        paused = lab.get_attribute('data-frame')
        page.wait_for_timeout(400)
        assert lab.get_attribute('data-frame') == paused
        frame.locator('#end').click()
        expect(lab).to_have_attribute('data-outcome','accepted')
        assert frame.locator('body').evaluate('() => window.__turingSceneInstance') == instance
        # The same canvas survives other tabs and subsequent runs.
        page.get_by_role('tab',name='Configurador',exact=True).click()
        expect(page.locator('.profile-title-line')).to_contain_text('Cambiar')
        title = page.locator('.profile-title-line strong').bounding_box()
        action = page.locator('.change-profile').bounding_box()
        assert action['x'] - (title['x']+title['width']) < 30
        page.locator('#settings_bar').screenshot(path=str(OUTPUT/'uso-principal-corregido.png'))
        page.get_by_role('tab',name='Teoría funcional',exact=True).click()
        assert frame.locator('body').evaluate('() => window.__turingSceneInstance') == instance
        phone = browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
        phone.on('pageerror',lambda e:errors.append(str(e)))
        phone.goto(URL)
        phone.get_by_role('button',name='More tabs',exact=True).click()
        phone.locator('.overflow-dropdown').get_by_role('button',name='Teoría funcional',exact=True).click()
        phone.locator('iframe.turing-studio').scroll_into_view_if_needed()
        mobile_frame = phone.frame_locator('iframe.turing-studio')
        expect(mobile_frame.locator('canvas')).to_be_visible(timeout=30000)
        simulate(phone,mobile_frame,'AM5','AM5')
        mobile_frame.locator('#end').click()
        expect(mobile_frame.locator('#turing-lab')).to_have_attribute('data-outcome','accepted')
        assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
        assert mobile_frame.locator('body').evaluate('() => document.documentElement.scrollWidth<=innerWidth+2')
        mobile_frame.locator('#turing-lab').screenshot(path=str(OUTPUT/'turing-3d-movil.png'))
        assert not errors, errors
        print('OK: cinta 3D, transiciones reales, adelante/atrás, reproducción/pausa/velocidad, búsqueda por paso, repetición, aceptación/rechazo/vacío/Unicode/entrada inválida/límite, escena persistente, movimiento reducido y móvil. Selector de uso agrupado. Sin errores JavaScript.')
    except Exception:
        page.screenshot(path=str(OUTPUT/'turing-ui-error.png'),full_page=True)
        print('Errores JavaScript:',errors)
        raise
    finally:
        browser.close()
