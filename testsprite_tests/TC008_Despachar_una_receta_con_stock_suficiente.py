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
        # window.confirm. Sin este handler Playwright cancela el diálogo y el
        # despacho nunca se ejecuta (causa real del fallo original). Se acepta
        # siempre la confirmación.
        page.on("dialog", lambda dialog: asyncio.ensure_future(dialog.accept()))

        # Interact with the page elements to simulate user flow
        # -> navigate
        await page.goto("http://localhost:4200/")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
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
        
        # -> Open the “Recetas y despacho” section to inspect available recipes and dispatch controls.
        # Recetas y despacho link
        elem = page.get_by_role("link", name="Recetas y despacho")
        await elem.click(timeout=10000)
        
        # -> Set the shared “Raciones a preparar” field to 40 and inspect the updated recipe availability.
        # raciones number field
        elem = page.get_by_role("spinbutton", name="Raciones a preparar")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("40")
        
        # -> Recalculate recipe availability using the entered 40 portions and verify the eligible recipe's updated dispatch option.
        # Recalcular button
        elem = page.get_by_role("button", name="Recalcular")
        await elem.click(timeout=10000)
        
        # -> Despachar 40 raciones de la receta visible y verificar la confirmación en pantalla.
        # Corrección QA (29/11/2026): la app muestra UNA receta por día («receta
        # del día», HU-12); el selector por nombre fijo del export no existe en
        # pantalla. Se despacha la tarjeta visible (40 raciones ya calculadas).
        # Despachar 40 raciones button (tarjeta de la receta del día)
        elem = page.get_by_role("article").get_by_role("button", name=re.compile(r"Despachar \d+ raciones"))
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Debe mostrarse una confirmación de éxito después del despacho.
        # Corrección QA (29/11/2026): la confirmación NO vive dentro de <app-recetas>;
        # el componente `app-toasts` (raíz) emite «Se sirvieron N raciones…».
        # Assert: Expected a success confirmation for the dispatch to be visible.
        await expect(page.locator("app-toasts")).to_contain_text("Se sirvieron", timeout=15000), "Expected a success confirmation for the dispatch to be visible."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    