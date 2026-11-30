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
        
        # -> Open the dirigenta sign-in page using the visible “Soy dirigenta, iniciar sesión” link.
        # Soy dirigenta, iniciar sesión link
        elem = page.get_by_role("link", name="Soy dirigenta, iniciar sesión")
        await elem.click(timeout=10000)
        
        # -> Open the sign-in page using the visible “Iniciar Sesión” link.
        # Iniciar Sesión link
        elem = page.get_by_role("banner").get_by_role("link", name="Iniciar Sesión")
        await elem.click(timeout=10000)
        
        # -> Enter the provided DIRIGENTA email and password, then submit the “Entrar” form.
        # Ej.: dirigenta@ayni.org text field
        elem = page.get_by_role("textbox", name="Usuario o correo electrónico *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("dirigenta@ayni.org")
        
        # -> Enter the provided DIRIGENTA email and password, then submit the “Entrar” form.
        # •••••••• password field
        elem = page.get_by_role("textbox", name="Contraseña *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Dirigenta1234!")
        
        # -> Enter the provided DIRIGENTA email and password, then submit the “Entrar” form.
        # Entrar button
        elem = page.get_by_role("button", name="Entrar")
        await elem.click(timeout=10000)
        
        # Corrección QA (29/11/2026): se espera explícitamente la navegación al
        # panel antes de buscar «Mi olla» (evita la carrera detectada en la
        # re-ejecución en lote, donde el clic se buscaba antes del redirect).
        await page.wait_for_url(re.compile("/panel"), timeout=15000)
        
        # -> Abrir «Mi olla» desde la navegación lateral del panel autenticado.
        # Corrección QA (29/11/2026): el export hacía un bucle de clics al
        # logotipo (que lleva a la portada pública «/») y luego exigía la URL
        # «/panel», imposible de cumplir. Se navega directamente a «Mi olla»
        # (/panel/mi-olla), que es el objeto del caso.
        # Mi olla link
        elem = page.get_by_role("link", name="Mi olla")
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> La URL debe corresponder al panel autenticado (Mi olla = /panel/mi-olla).
        # Assert: Expected the URL to include “/panel” for the main dashboard.
        await expect(page).to_have_url(re.compile("/panel"), timeout=15000), "Expected the URL to include \u201c/panel\u201d for the main dashboard."
        
        # --> La vista «Mi olla» debe mostrar el estado diario activo de la olla.
        # Corrección QA (29/11/2026): aserción de contenido real del caso
        # («estado diario»), que el export no llegaba a verificar.
        await expect(page.get_by_text("Estado diario").first).to_be_visible(timeout=15000), "Expected the daily status section to be visible in Mi Olla."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
