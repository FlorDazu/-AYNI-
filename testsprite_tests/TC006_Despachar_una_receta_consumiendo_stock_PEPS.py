import asyncio
import re
from playwright import async_api
from playwright.async_api import expect

async def run_test():
    pw = None
    browser = None
    context = None

    try:
        # Start a Playwright session in asynchronous mode
        pw = await async_api.async_playwright().start()

        # Launch a Chromium browser in headless mode with custom arguments
        browser = await pw.chromium.launch(
            headless=True,
            args=[
                "--window-size=1280,720",
                "--disable-dev-shm-usage",
                "--ipc=host",
                # "--single-process" eliminado (QA 29/11/2026): crashea chrome-headless-shell
                # v1255 con TargetClosedError; el caso pasa sin ese argumento.
            ],
        )

        # Create a new browser context (like an incognito window)
        context = await browser.new_context()
        # Wider default timeout to match the agent's DOM-stability budget;
        # auto-waiting Playwright APIs (expect, locator.wait_for) inherit this.
        context.set_default_timeout(15000)

        # Open a new page in the browser context
        page = await context.new_page()

        # Corrección QA (29/11/2026): el botón «Despachar» de recetas abre un
        # window.confirm; sin este handler Playwright lo cancela y el despacho
        # nunca se ejecuta. Se acepta siempre la confirmación.
        page.on("dialog", lambda dialog: asyncio.ensure_future(dialog.accept()))

        # Interact with the page elements to simulate user flow
        # -> navigate
        await page.goto("http://localhost:4200/")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
        # -> Abrir el formulario de inicio de sesión desde la portada de AYNI.
        # Iniciar Sesión link
        elem = page.get_by_role("banner").get_by_role("link", name="Iniciar Sesión")
        await elem.click(timeout=10000)
        
        # -> Completar el formulario de acceso de dirigenta y enviar con “Entrar”.
        # Ej.: dirigenta@ayni.org text field
        elem = page.get_by_role("textbox", name="Usuario o correo electrónico *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("dirigenta@ayni.org")
        
        # -> Completar el formulario de acceso de dirigenta y enviar con “Entrar”.
        # •••••••• password field
        elem = page.get_by_role("textbox", name="Contraseña *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Dirigenta1234!")
        
        # -> Completar el formulario de acceso de dirigenta y enviar con “Entrar”.
        # Entrar button
        elem = page.get_by_role("button", name="Entrar")
        await elem.click(timeout=10000)
        
        # -> Open the “Recetas y despacho” section to inspect available recipes and dispatch controls.
        # Corrección QA (29/11/2026): la app muestra UNA receta por día (HU-12).
        # El caso despacha «Guiso de Lentejas con Pollo y Arroz» (id_receta=1), así
        # que se fija esa receta del día en localStorage antes de entrar al módulo.
        await page.evaluate("""() => {
            const f = new Date();
            const hoy = `${f.getFullYear()}-${String(f.getMonth() + 1).padStart(2, '0')}-${String(f.getDate()).padStart(2, '0')}`;
            localStorage.setItem('ayni_receta_del_dia', JSON.stringify({ fecha: hoy, id: 1 }));
        }""")
        # Recetas y despacho link
        elem = page.get_by_role("link", name="Recetas y despacho")
        await elem.click(timeout=10000)
        
        # -> Dispatch 50 portions of “Guiso de Lentejas con Pollo y Arroz” and inspect the confirmation or success feedback.
        # Corrección QA (29/11/2026): se usa la tarjeta visible (receta del día ya
        # fijada arriba) en lugar de un selector por texto del export.
        # Despachar 50 raciones button
        elem = page.get_by_role("article").get_by_role("button", name=re.compile(r"Despachar \d+ raciones"))
        await elem.click(timeout=10000)
        
        # -> Open “Kardex y reportes” to check whether the recipe dispatch and its stock movements by lot were recorded.
        # Kardex y reportes link
        elem = page.get_by_role("link", name="Kardex y reportes")
        await elem.click(timeout=10000)
        
        # -> Abrir «Kardex y reportes» para comprobar si el despacho y sus movimientos de stock por lote quedaron registrados.
        # Kardex y reportes link
        elem = page.get_by_role("link", name="Kardex y reportes")
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> The kardex records the 50-portion Guiso de Lentejas con Pollo y Arroz dispatch.
        # Assert-outcome: not verified — the export-time check could not be evaluated
        # Assert: The kardex records the 50-portion recipe dispatch.
        await expect(page.locator("tbody").nth(0)).to_contain_text("Preparaci\u00f3n de receta: Guiso de Lentejas con Pollo y Arroz (50 raciones)", timeout=15000), "The kardex records the 50-portion recipe dispatch."
        
        # --> The kardex displays recipe-dispatch stock movements assigned to ingredient lots.
        # Corrección QA (29/11/2026): los xpaths absolutos tr[12]/tr[10] dependían
        # de la posición de las filas al momento de exportar (y del historial de
        # movimientos). Se verifica sobre la fila real del despacho que el
        # movimiento lleve su código de lote (LT-#####).
        # Assert: A recipe-dispatch movement is assigned to a lot.
        fila_despacho = page.locator("tbody tr", has_text="de receta: Guiso de Lentejas con Pollo y Arroz (50 raciones)").first
        await expect(fila_despacho).to_contain_text(re.compile(r"LT-\d{5}"), timeout=15000), "A recipe-dispatch movement is assigned to a lot."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    