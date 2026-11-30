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
        # window.confirm. Sin este handler Playwright cancela el diálogo, el
        # despacho nunca se ejecuta y la página "queda vacía" (causa real del
        # bloqueo original). Se acepta siempre la confirmación.
        page.on("dialog", lambda dialog: asyncio.ensure_future(dialog.accept()))

        # Interact with the page elements to simulate user flow
        # -> navigate
        await page.goto("http://localhost:4200/")
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
        except Exception:
            pass
        
        # -> Abrir “Iniciar Sesión” y revisar los campos del formulario de acceso.
        # Iniciar Sesión link
        elem = page.get_by_role("banner").get_by_role("link", name="Iniciar Sesión")
        await elem.click(timeout=10000)
        
        # -> Completar los campos «Usuario o correo electrónico» y «Contraseña» y enviar el formulario con «Entrar».
        # Ej.: dirigenta@ayni.org text field
        elem = page.get_by_role("textbox", name="Usuario o correo electrónico *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("dirigenta@ayni.org")
        
        # -> Completar los campos «Usuario o correo electrónico» y «Contraseña» y enviar el formulario con «Entrar».
        # •••••••• password field
        elem = page.get_by_role("textbox", name="Contraseña *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Dirigenta1234!")
        
        # -> Completar los campos «Usuario o correo electrónico» y «Contraseña» y enviar el formulario con «Entrar».
        # Entrar button
        elem = page.get_by_role("button", name="Entrar")
        await elem.click(timeout=10000)
        
        # -> Abrir «Recetas y despacho» y revisar las recetas disponibles y el flujo de despacho.
        # Recetas y despacho link
        elem = page.get_by_role("link", name="Recetas y despacho")
        await elem.click(timeout=10000)
        
        # -> Dispatch 50 rations of the visible recipe and inspect the visible confirmation.
        # Corrección QA (29/11/2026): la app muestra UNA receta por día («receta
        # del día», HU-12); los selectores por nombre fijo del export no existen
        # en pantalla. Se despacha la tarjeta visible, que es el mismo flujo del
        # caso (50 raciones por defecto).
        # Despachar 50 raciones button (tarjeta de la receta del día)
        elem = page.get_by_role("article").get_by_role("button", name=re.compile(r"Despachar \d+ raciones"))
        await elem.click(timeout=10000)
        
        # -> Revisar la tarjeta de la receta y la confirmación visible del despacho, desplazándose hacia abajo en la página.
        await page.mouse.wheel(0, 300)
        
        # --> Assertions to verify final state
        
        # --> El despacho debe mostrar la confirmación visible en el toast de éxito.
        # Corrección QA (29/11/2026): la confirmación NO vive dentro de <app-recetas>;
        # el componente `app-toasts` (raíz) emite «Se sirvieron N raciones…».
        # Assert: Expected the recipe dispatch to show a completion confirmation.
        await expect(page.locator("app-toasts")).to_contain_text("Se sirvieron", timeout=15000), "Expected the recipe dispatch to show a completion confirmation."
        
        # Corrección QA (29/11/2026): se elimina el `raise AssertionError` fijo que
        # marcaba BLOQUEADO aunque el flujo terminara bien; el resultado real lo
        # decide la aserción anterior.
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
