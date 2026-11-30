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
        
        # --> Assertions to verify final state
        
        # --> La portada pública muestra indicadores de impacto, incluidos los de beneficiarios.
        await page.locator("section").filter(has_text="Encuentra ollas comunes cerca").locator("span").first.nth(0).scroll_into_view_if_needed()
        # Assert-outcome: not verified — the export-time check could not be evaluated
        # Assert: El indicador destacado de la portada debe estar visible.
        await expect(page.locator("section").filter(has_text="Encuentra ollas comunes cerca").locator("span").first.nth(0)).to_be_visible(timeout=15000), "El indicador destacado de la portada debe estar visible."
        
        # --> Los enlaces para explorar el directorio y las ollas están disponibles en la portada.
        await page.get_by_role("link", name="Ver directorio completo").nth(0).scroll_into_view_if_needed()
        # Assert-outcome: not verified — the export-time check could not be evaluated
        # Assert: El enlace al directorio completo debe estar visible.
        await expect(page.get_by_role("link", name="Ver directorio completo").nth(0)).to_be_visible(timeout=15000), "El enlace al directorio completo debe estar visible."
        await page.get_by_role("link", name="Ver todas las ollas").nth(0).scroll_into_view_if_needed()
        # Assert-outcome: not verified — the export-time check could not be evaluated
        # Assert: El enlace para ver todas las ollas debe estar visible.
        await expect(page.get_by_role("link", name="Ver todas las ollas").nth(0)).to_be_visible(timeout=15000), "El enlace para ver todas las ollas debe estar visible."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    