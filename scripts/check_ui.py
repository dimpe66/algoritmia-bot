"""Prueba de la experiencia de armado real. Requiere app.py en ejecución."""
import json
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'.artifacts'
OUTPUT.mkdir(exist_ok=True)
URL=os.environ.get('APP_URL','http://127.0.0.1:7861')


def snapshot(page):
    return json.loads(page.locator('#scene_state [data-build]').get_attribute('data-build'))


with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,args=['--enable-unsafe-swiftshader'],channel=os.environ.get('PLAYWRIGHT_CHANNEL'))
    page=browser.new_page(viewport={'width':1440,'height':1100},color_scheme='light')
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    try:
        page.goto(URL)
        expect(page.locator('.option-card').first).to_be_visible(timeout=60000)
        assert not any(c['type']=='chatbot' for c in page.request.get(URL+'/config').json()['components'])
        expect(page.locator('#build_edit_bar')).to_have_count(0)
        expect(page.locator('#guided_header [data-stage]')).to_have_count(8)
        expect(page.locator('#guided_controls [data-remove-part]')).to_have_count(0)
        expect(page.locator('#guided_controls [data-open-platform]')).to_have_count(0)
        frame=page.frame_locator('iframe.pc-studio')
        expect(frame.locator('canvas')).to_be_visible(timeout=30000)
        expect(frame.locator('#loading')).to_have_count(0)
        instance=frame.locator('body').evaluate('() => window.__sceneInstance')
        assert page.locator('#settings_bar').bounding_box()['height']<210, 'Panel de contexto demasiado alto'
        expect(page.locator('#guided_next')).to_be_disabled()
        page.screenshot(path=str(OUTPUT/'basico-inicial.png'),full_page=True)
        # Stage navigation allows revisiting or skipping categories without editing the build.
        page.locator('[data-stage="gpu"]').click()
        expect(page.locator('.stage-category')).to_have_text('GPU')
        expect(page.locator('[data-stage="gpu"]')).to_have_attribute('aria-current','step')
        assert snapshot(page)['components']=={}
        page.locator('[data-stage="cpu"]').focus()
        page.locator('[data-stage="cpu"]').press('Enter')
        expect(page.locator('.stage-category')).to_have_text('CPU')
        expect(page.locator('[data-stage="cpu"]')).to_be_focused()
        page.locator('[data-open-profiles]').click()
        expect(page.locator('.profile-dialog')).to_be_visible()
        expect(page.locator('.profile-option')).to_have_count(10)
        assert page.locator('.software-icon svg').count()>10
        page.screenshot(path=str(OUTPUT/'perfiles.png'),full_page=True)
        page.locator('[data-profile="Programacion"]').click()
        expect(page.locator('.profile-opener')).to_contain_text('Programación')
        expect(page.locator('.cards-explainer')).to_contain_text('Programación')
        page.locator('.option-card').first.click()
        expect(page.locator('.option-card').first).to_have_attribute('aria-pressed','true')
        expect(page.locator('#guided_next')).to_be_enabled()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','1')
        expect(page.locator('[data-stage="cpu"]')).to_have_class(re.compile('is-complete'))
        expect(page.locator('#guided_controls [data-open-platform]')).to_be_visible()
        page.locator('[data-stage="psu"]').click()
        expect(page.locator('.stage-category')).to_have_text('Fuente')
        expect(page.locator('#guided_controls [data-open-platform]')).to_have_count(0)
        assert len(snapshot(page)['components'])==1
        page.locator('[data-stage="cpu"]').click()
        expect(page.locator('#guided_controls [data-open-platform]')).to_be_visible()
        page.locator('#guided_header').screenshot(path=str(OUTPUT/'etapas-y-acciones-cpu.png'))
        page.locator('#guided_next').click()
        expect(page.locator('.stage-category')).to_have_text('Motherboard')
        expect(page.locator('#guided_controls [data-open-platform]')).to_have_count(0)
        page.locator('.option-card').first.click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','2')
        frame.locator('#explode').click()
        expect(frame.locator('#explode')).to_have_attribute('aria-pressed','true')
        frame.locator('#zoom-in').click()
        page.get_by_label('Experto · todos los datos',exact=True).check()
        expect(page.get_by_text('Build actual',exact=True)).to_be_visible()
        cpu=page.locator('.expert-selector input').first
        cpu.click()
        menu=page.get_by_role('listbox')
        expect(menu).to_be_visible()
        assert menu.evaluate('e=>e.scrollHeight>e.clientHeight'), 'El menú no tiene un área de scroll'
        menu.hover()
        page.mouse.wheel(0,500)
        page.wait_for_function('document.querySelector("[role=listbox]").scrollTop>0')
        page.get_by_role('option').last.click()
        page.wait_for_function('JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components.cpu?.id==="i9_13900k"')
        page.screenshot(path=str(OUTPUT/'experto.png'),full_page=True)
        page.get_by_label('Básico · guiado 3D',exact=True).check()
        assert frame.locator('body').evaluate('() => window.__sceneInstance')==instance
        before=snapshot(page)['components']
        page.locator('#guided_auto').click()
        expect(page.locator('#auto_confirm_dialog')).to_be_visible()
        page.locator('[data-cancel-auto]').click()
        assert snapshot(page)['components']==before, 'Cancelar modificó la selección'
        page.get_by_label('$ Máximo (USD)',exact=True).fill('50')
        page.get_by_label('$ Máximo (USD)',exact=True).press('Tab')
        expect(page.locator('[data-budget-error]')).to_contain_text('mínimo')
        expect(page.locator('#guided_auto')).to_be_disabled()
        assert snapshot(page)['components']==before
        page.get_by_label('$ Mínimo (USD)',exact=True).fill('0')
        page.get_by_label('$ Mínimo (USD)',exact=True).press('Tab')
        expect(page.locator('#guided_auto')).to_be_enabled()
        page.locator('#guided_auto').click()
        page.locator('[data-confirm-auto]').click()
        expect(page.get_by_text(re.compile('No encontré una configuración completa')).first).to_be_visible(timeout=15000)
        assert snapshot(page)['components']==before, 'Un armado imposible borró las elecciones anteriores'
        page.get_by_label('$ Máximo (USD)',exact=True).fill('1500')
        page.get_by_label('$ Máximo (USD)',exact=True).press('Tab')
        page.get_by_label('$ Mínimo (USD)',exact=True).fill('900')
        page.get_by_label('$ Mínimo (USD)',exact=True).press('Tab')
        page.locator('#guided_auto').click()
        page.locator('[data-confirm-auto]').click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','8',timeout=60000)
        expect(page.locator('#guided_controls')).to_contain_text('Tu PC está completa')
        if frame.locator('#explode').get_attribute('aria-pressed')=='true':frame.locator('#explode').click()
        frame.locator('#home').click()
        frame.locator('#power').click()
        expect(frame.locator('#power')).to_have_attribute('aria-pressed','true')
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUTPUT/'basico-completo.png'),full_page=True)
        for _ in range(2):
            frame.locator('#explode').click()
            page.wait_for_timeout(900)
            frame.locator('#explode').click()
            page.wait_for_timeout(900)
        frame.locator('#explode').click()
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUTPUT/'despiece-sin-caidas.png'),full_page=True)
        frame.locator('#explode').click()
        page.locator('#guided_next').click()
        expect(page.locator('.review-dialog')).to_be_visible(timeout=30000)
        expect(page.locator('.review-row')).to_have_count(8)
        page.screenshot(path=str(OUTPUT/'resumen-pc.png'),full_page=True)
        with page.expect_download() as download:page.locator('.download-build').click()
        path=OUTPUT/'mi-pc-prueba.pdf'
        download.value.save_as(str(path))
        assert path.read_bytes().startswith(b'%PDF')
        page.locator('[data-close-review]').first.click()
        cost=sum(item['price'] for item in snapshot(page)['components'].values())
        page.get_by_label('$ Máximo (USD)',exact=True).fill('1000')
        page.get_by_label('$ Máximo (USD)',exact=True).press('Tab')
        expect(page.locator('[data-saving]').first).to_be_visible(timeout=30000)
        page.screenshot(path=str(OUTPUT/'sugerencias-presupuesto.png'),full_page=True)
        saving=page.locator('[data-saving]').first
        saving.click()
        page.wait_for_function('document.querySelector("#scene_state [data-build]") && Object.values(JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components).reduce((s,x)=>s+x.price,0)<'+str(cost))
        assert sum(item['price'] for item in snapshot(page)['components'].values())<cost
        before_edit=snapshot(page)
        category=before_edit['category']
        removed=before_edit['components'][category]
        remaining={cat:item for cat,item in before_edit['components'].items() if cat!=category}
        page.locator('#guided_controls [data-remove-part]').click()
        page.wait_for_function('(cat)=>!JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components[cat]',arg=category)
        assert snapshot(page)['components']==remaining,'Quitar una pieza modificó otras selecciones'
        expect(page.locator('#guided_controls [data-remove-part]')).to_have_count(0)
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','7')
        page.locator('[data-component="'+removed['id']+'"]').click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','8')
        page.locator('[data-stage="cpu"]').click()
        expect(page.locator('.stage-category')).to_have_text('CPU')
        before_platform=snapshot(page)['components']
        page.locator('#guided_controls [data-open-platform]').click()
        expect(page.locator('#edit_confirm_dialog')).to_be_visible()
        expect(page.locator('#edit-description')).to_contain_text('los ocho componentes')
        expect(page.locator('[data-confirm-edit]')).to_have_text('Reiniciar y cambiar plataforma')
        page.locator('[data-cancel-edit]').click()
        assert snapshot(page)['components']==before_platform,'Cancelar el cambio de plataforma modificó piezas'
        page.locator('#guided_controls [data-open-platform]').click()
        page.keyboard.press('Escape')
        expect(page.locator('#edit_confirm_dialog')).not_to_be_visible()
        assert snapshot(page)['components']==before_platform
        page.locator('#guided_controls [data-open-platform]').click()
        page.locator('[data-confirm-edit]').click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','0')
        assert snapshot(page)['category']=='cpu'
        expect(page.locator('#guided_controls [data-open-platform]')).to_have_count(0)
        assert snapshot(page)['components']=={},'Cambiar de plataforma conservó piezas que podrían restringir la nueva PC'
        expect(page.locator('.guided-summary strong')).to_have_text('$0')
        expect(page.get_by_label('$ Máximo (USD)',exact=True)).to_have_value('1000')
        expect(page.locator('.profile-opener')).to_contain_text('Programación')
        brands=page.locator('.card-brand').all_text_contents()
        assert 'Intel' in brands and 'AMD' in brands,'El cambio de plataforma no liberó ambas marcas'
        page.screenshot(path=str(OUTPUT/'cambio-plataforma.png'),full_page=True)
        page.locator('[data-component="ryzen_7_7700"]').click()
        page.locator('#guided_next').click()
        expect(page.locator('.stage-category')).to_have_text('Motherboard')
        expect(page.locator('.option-card').first).to_be_visible()
        assert snapshot(page)['components']['cpu']['id']=='ryzen_7_7700'
        page.locator('[data-stage="cpu"]').click()
        expect(page.locator('.stage-category')).to_have_text('CPU')
        page.locator('#guided_controls [data-open-platform]').click()
        page.locator('[data-confirm-edit]').click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','0')
        page.locator('.option-card').filter(has=page.locator('.card-brand',has_text='Intel')).first.click()
        page.wait_for_function('JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components.cpu?.brand==="Intel"')
        page.locator('#guided_next').click()
        page.locator('.option-card').first.click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','2')
        chosen=snapshot(page)['components']
        assert chosen['cpu']['socket']==chosen['motherboard']['socket']
        page.get_by_label('Experto · todos los datos',exact=True).check()
        before_reset=snapshot(page)['components']
        page.locator('#expert_reset_build').click()
        expect(page.locator('#edit_confirm_dialog')).to_be_visible()
        page.locator('[data-cancel-edit]').click()
        assert snapshot(page)['components']==before_reset,'Cancelar el reinicio modificó piezas'
        page.locator('#expert_reset_build').click()
        page.locator('[data-confirm-edit]').click()
        page.wait_for_function('Object.keys(JSON.parse(document.querySelector("#scene_state [data-build]").dataset.build).components).length===0')
        expect(page.get_by_label('$ Máximo (USD)',exact=True)).to_have_value('1000')
        expect(page.locator('.profile-opener')).to_contain_text('Programación')
        page.get_by_label('Básico · guiado 3D',exact=True).check()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','0')
        assert frame.locator('body').evaluate('() => window.__sceneInstance')==instance
        expect(page.locator('#guided_controls [data-remove-part]')).to_have_count(0)
        # Guided reset is tucked into the build options at the bottom of the panel.
        page.locator('.option-card').first.click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','1')
        page.locator('#guided_build_tools summary').click()
        page.locator('#guided_build_tools [data-open-reset]').click()
        expect(page.locator('#edit_confirm_dialog')).to_be_visible()
        page.locator('[data-confirm-edit]').click()
        expect(frame.locator('#studio')).to_have_attribute('data-selected-count','0')
        expect(page.locator('#guided_build_tools summary')).to_have_count(0)
        page.get_by_role('tab',name='Prolog',exact=True).click()
        expect(page.get_by_text('SWI-Prolog respondiendo.',exact=False)).to_be_visible()
        goal=page.get_by_label('Consulta Prolog',exact=True)
        goal.fill("compatible_cpu_mb('ryzen_7_7700', MB)")
        page.get_by_role('button',name='Consultar',exact=True).click()
        expect(page.get_by_label('Respuesta del motor',exact=True)).to_have_value(re.compile('msi_b650'),timeout=15000)
        goal.fill("compatible_cpu_mb('ryzen_7_7700', 'gigabyte_b760m')")
        goal.press('Enter')
        expect(page.get_by_label('Respuesta del motor',exact=True)).to_have_value(re.compile('false'),timeout=15000)
        phone=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,reduced_motion='reduce',color_scheme='light')
        phone.on('pageerror',lambda error:errors.append(str(error)))
        phone.goto(URL)
        expect(phone.locator('.option-card').first).to_be_visible(timeout=60000)
        mf=phone.frame_locator('iframe.pc-studio')
        expect(mf.locator('canvas')).to_be_visible(timeout=30000)
        expect(mf.locator('#rotate')).to_have_attribute('aria-pressed','false')
        assert phone.evaluate('document.documentElement.scrollWidth<=innerWidth+2'), 'Overflow horizontal en móvil'
        expect(phone.locator('[data-stage]')).to_have_count(8)
        phone.locator('[data-stage="storage"]').click()
        expect(phone.locator('.stage-category')).to_have_text('Almacenamiento')
        phone.locator('[data-stage="cpu"]').click()
        expect(phone.locator('.stage-category')).to_have_text('CPU')
        phone.locator('[data-open-profiles]').click()
        expect(phone.locator('.profile-dialog')).to_be_visible()
        phone.locator('[data-profile="Uso general"]').click()
        expect(phone.locator('.profile-opener')).to_contain_text('Uso general')
        phone.screenshot(path=str(OUTPUT/'movil.png'),full_page=True)
        assert not errors,errors
        print('OK: navegación por ocho puntos con mouse/teclado, acciones contextuales de CPU, quitar piezas, reinicio al pie del panel y en experto, guía sin chat, perfiles, scroll experto, escena persistente, despiece, resumen PDF, ahorro, Prolog, móvil y movimiento reducido. Sin errores JavaScript.')
    except Exception:
        page.screenshot(path=str(OUTPUT/'ui-error.png'),full_page=True)
        print('Errores JavaScript:',errors)
        raise
    finally:
        browser.close()
