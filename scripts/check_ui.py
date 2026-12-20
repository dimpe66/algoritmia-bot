"""Verificación funcional y capturas de la app real. Requiere app.py en ejecución."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / '.artifacts'
OUTPUT.mkdir(exist_ok=True)
URL = os.environ.get('APP_URL', 'http://127.0.0.1:7861')


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport={'width':1440,'height':1100}, device_scale_factor=1)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    choices = page.locator('#guided_choices input[type=radio]')
    expect(choices.first).to_be_visible(timeout=60000)
    frame = page.frame_locator('iframe.pc-studio')
    expect(frame.locator('canvas')).to_be_visible(timeout=30000)
    expect(frame.locator('#loading')).to_have_count(0)
    instance = frame.locator('body').evaluate('() => window.__sceneInstance')
    page.screenshot(path=str(OUTPUT/'basico-inicial.png'), full_page=True)
    expect(page.locator('#guided_next')).to_be_disabled()
    choices.first.check()
    expect(page.locator('#guided_next')).to_be_enabled()
    expect(frame.locator('#studio')).to_have_attribute('data-selected-count', '1')
    page.locator('#guided_next').click()
    expect(page.locator('.guided-kicker')).to_contain_text('MOTHERBOARD')
    page.locator('#guided_choices input[type=radio]').first.check()
    expect(frame.locator('#studio')).to_have_attribute('data-selected-count', '2')
    frame.locator('#explode').click()
    expect(frame.locator('#explode')).to_have_attribute('aria-pressed','true')
    frame.locator('#zoom-in').click()
    frame.locator('#home').click()
    page.get_by_label('Experto · todos los datos', exact=True).check()
    expect(page.get_by_text('Selección directa · todos los componentes', exact=True)).to_be_visible()
    expect(page.get_by_text('Build actual', exact=True)).to_be_visible()
    page.screenshot(path=str(OUTPUT/'experto.png'), full_page=True)
    page.get_by_label('Básico · guiado 3D', exact=True).check()
    expect(page.locator('.guided-kicker')).to_contain_text('MOTHERBOARD')
    assert frame.locator('body').evaluate('() => window.__sceneInstance') == instance, 'Se reinició la escena al cambiar de modo'
    page.locator('#guided_auto').click()
    expect(frame.locator('#studio')).to_have_attribute('data-selected-count','8',timeout=60000)
    expect(page.locator('#guided_controls')).to_contain_text('Tu PC está completa')
    if frame.locator('#explode').get_attribute('aria-pressed') == 'true':
        frame.locator('#explode').click()
    frame.locator('#home').click()
    frame.locator('#power').click()
    expect(frame.locator('#power')).to_have_attribute('aria-pressed','true')
    # Esperar la convergencia del montaje, no solo la respuesta del servidor.
    page.wait_for_timeout(2000)
    page.screenshot(path=str(OUTPUT/'basico-completo.png'), full_page=True)
    page.get_by_role('tab',name='Prolog',exact=True).click()
    expect(page.get_by_text('SWI-Prolog respondiendo.',exact=False)).to_be_visible()
    page.get_by_label('Consulta Prolog',exact=True).fill("compatible_cpu_mb('ryzen_7_7700', MB)")
    page.get_by_role('button',name='Consultar',exact=True).click()
    expect(page.get_by_label('Respuesta del motor',exact=True)).to_have_value(__import__('re').compile('msi_b650'),timeout=15000)
    page.get_by_label('Consulta Prolog',exact=True).fill("compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m')")
    page.get_by_label('Consulta Prolog',exact=True).press('Enter')
    expect(page.get_by_label('Respuesta del motor',exact=True)).to_have_value(__import__('re').compile('false'),timeout=15000)
    mobile = browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce')
    phone = mobile.new_page()
    phone.on('pageerror', lambda error: errors.append(str(error)))
    phone.goto(URL)
    expect(phone.locator('#guided_choices input[type=radio]').first).to_be_visible(timeout=60000)
    mf = phone.frame_locator('iframe.pc-studio')
    expect(mf.locator('canvas')).to_be_visible(timeout=30000)
    expect(mf.locator('#rotate')).to_have_attribute('aria-pressed','false')
    assert phone.evaluate('document.documentElement.scrollWidth <= innerWidth + 2'), 'Overflow horizontal en móvil'
    phone.screenshot(path=str(OUTPUT/'movil.png'),full_page=True)
    assert not errors, errors
    print('OK: WebGL, selección, pasos, despiece, zoom, modos con escena persistente, armado completo, encendido, Prolog, móvil y movimiento reducido. Sin errores JavaScript.')
    browser.close()
