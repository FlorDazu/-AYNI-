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

        # Interact with the page elements to simulate user flow
        # -> navigate
        await page.goto("http://localhost:4200/")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
        # -> Abrir el directorio público mediante el enlace “Buscar Ollas”.
        # Buscar Ollas link
        elem = page.get_by_label("Navegación principal").get_by_role("link", name="Buscar Ollas")
        await elem.click(timeout=10000)
        
        # -> Open the public listing for “Olla Común Corazón Solidario” to view its detail page.
        # Olla Común Corazón Solidario link
        elem = page.get_by_role("link", name="Olla Común Corazón Solidario")
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> La ficha pública de la olla está abierta.
        # Assert-outcome: not verified — the export-time check could not be evaluated
        # Assert: La URL corresponde a una ficha de olla.
        await expect(page).to_have_url(re.compile("/ollas/"), timeout=15000), "La URL corresponde a una ficha de olla."
        
        # --> La ficha muestra información pública de la olla.
        await page.get_by_text("Distrito").nth(0).scroll_into_view_if_needed()
        # Assert-outcome: not verified — the export-time check could not be evaluated
        # Assert: Se muestra información pública de la olla.
        await expect(page.get_by_text("Distrito").nth(0)).to_be_visible(timeout=15000), "Se muestra informaci\u00f3n p\u00fablica de la olla."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    