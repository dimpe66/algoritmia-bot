"""Captura la interfaz actual para el informe mediante acciones reales de usuario."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'docs/assets'
URL = os.environ.get('APP_URL', 'http://127.0.0.1:7860')
BUILD = {
    'cpu':'ryzen_7_7700', 'motherboard':'msi_b650', 'ram':'kingston_16_ddr5',
    'gpu':'rtx_4060', 'storage':'kingston_nv2_1tb', 'psu':'corsair_650w',
    'case':'nzxt_h5_flow', 'cooler':'hyper_212',
}


def main():
    ASSETS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=['--enable-unsafe-swiftshader'])
        page = browser.new_page(viewport={'width':1440,'height':1100}, device_scale_factor=1.5,
                                color_scheme='dark', reduced_motion='reduce')
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        try:
            page.goto(URL)
            expect(page.locator('#guided_header h2')).to_have_text('Selección de procesador', timeout=60000)
            frame = page.frame_locator('iframe.pc-studio')
            expect(frame.locator('canvas')).to_be_visible(timeout=30000)
            for index, (category, component_id) in enumerate(BUILD.items()):
                expect(page.locator(f'[data-stage="{category}"]')).to_have_attribute('aria-current','step')
                page.locator(f'[data-component="{component_id}"]').click()
                page.wait_for_function('([category,id])=>JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components[category]?.id===id', arg=[category,component_id])
                if index < len(BUILD)-1:
                    page.locator('#guided_next').click()
            expect(frame.locator('#studio')).to_have_attribute('data-selected-count','8')
            page.locator('.decision-cards').evaluate('list=>{const selected=list.querySelector("[aria-pressed=true]");list.scrollTop+=selected.getBoundingClientRect().top-list.getBoundingClientRect().top-3;}')
            frame.locator('#home').click()
            frame.locator('canvas').evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
            page.locator('#guided_layout').screenshot(path=str(ASSETS/'configurador-basico.png'))
            page.locator('#guided_next').click()
            expect(page.locator('.review-dialog')).to_be_visible()
            expect(page.locator('#review-title')).to_have_text('Resumen de componentes')
            page.locator('.review-dialog').screenshot(path=str(ASSETS/'resumen-configuracion.png'))
            page.locator('[data-close-review]').first.click()
            page.get_by_role('tab', name='Teoría funcional', exact=True).click()
            page.locator('iframe.turing-studio').scroll_into_view_if_needed()
            turing = page.frame_locator('iframe.turing-studio')
            expect(turing.locator('canvas')).to_be_visible(timeout=30000)
            expect(turing.locator('h2')).to_have_text('Simulación de la cinta')
            page.get_by_label('Socket del CPU', exact=True).fill('AM5')
            page.get_by_label('Socket de la motherboard', exact=True).fill('AM5')
            page.get_by_role('button', name='Simular Máquina de Turing', exact=True).click()
            expect(turing.locator('#turing-lab')).to_have_attribute('data-state','q_lee')
            turing.locator('#timeline').evaluate('el=>{el.value=4;el.dispatchEvent(new Event("input",{bubbles:true}));}')
            expect(turing.locator('#turing-lab')).to_have_attribute('data-state','q_compara_A')
            turing.locator('canvas').evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
            turing.locator('#turing-lab').screenshot(path=str(ASSETS/'turing-cinta-3d.png'))
            assert not errors, errors
            manifest = dict(captured_at=datetime.now(timezone(timedelta(hours=-3))).isoformat(),
                            viewport={'width':1440,'height':1100}, device_scale_factor=1.5,
                            profile='Gaming', min_budget_usd=900, max_budget_usd=1500,
                            build=BUILD, turing_input='AM5#AM5', turing_frame=4,
                            images=['configurador-basico.png','resumen-configuracion.png','turing-cinta-3d.png'])
            (ROOT/'docs/capturas_informe.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
            print('Capturas actuales: configurador, resumen de componentes y cinta 3D. Sin errores JavaScript.')
        finally:
            browser.close()


if __name__=='__main__':
    main()
