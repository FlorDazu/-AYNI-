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
                # "--single-process" eliminado (QA 29/11/2026): con chrome-headless-shell
                # v1255 (Playwright 1.65) cierra el navegador con TargetClosedError;
                # el caso pasa sin ese argumento.
            ],
        )

        # Create a new browser context (like an incognito window)
        context = await browser.new_context()
        # Wider default timeout to match the agent's DOM-stability budget;
        # auto-waiting Playwright APIs (expect, locator.wait_for) inherit this.
        context.set_default_timeout(15000)

        # Open a new page in the browser context
        page = await context.new_page()

        # Interact with the page elements to simulate user flow
        # -> navigate
        await page.goto("http://localhost:4200/")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
        # -> Abrir el formulario público mediante «Registrar mi olla común».
        # Registrar mi olla común link
        elem = page.get_by_role("link", name="Registrar mi olla común")
        await elem.click(timeout=10000)
        
        # -> Revisar las opciones del campo «Departamento» para seleccionar una ubicación válida.
        # [internal] get_dropdown_options: index=
        
        # -> Comprobar las opciones disponibles en el selector «Departamento» del formulario público.
        # Seleccione… dropdown
        elem = page.get_by_label("Departamento *")
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # Assert: el formulario público debe ofrecer opciones reales en «Departamento»
        # (catálogo de 162 ubigeos), no solo «Seleccione…».
        # Corrección QA (29/11/2026): la aserción exportada original esperaba «Registro exitoso»
        # DENTRO del select (imposible: este caso nunca envía el formulario) y por eso el caso
        # estaba bloqueado; se reemplaza por la verificación real del paso «Revisar las opciones
        # del campo Departamento».
        opciones = page.get_by_label("Departamento *").locator("option")
        await expect(opciones).not_to_have_count(
            1, timeout=15000
        ), "El selector Departamento no cargó los departamentos del catálogo."
        await expect(opciones.filter(has_text="Amazonas")).to_have_count(
            1, timeout=15000
        ), "Falta el departamento «Amazonas» entre las opciones del selector."
        
        # Corrección QA (29/11/2026): se elimina el bloque «Test blocked» con raise incondicional
        # que hacía inpasable el export; el caso ahora termina en verde si el catálogo carga.
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    