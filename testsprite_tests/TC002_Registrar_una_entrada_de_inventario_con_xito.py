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
        
        # -> Abrir la pantalla de inicio de sesión desde el enlace «Iniciar Sesión».
        # Iniciar Sesión link
        elem = page.get_by_role("banner").get_by_role("link", name="Iniciar Sesión")
        await elem.click(timeout=10000)
        
        # -> Completar el correo y la contraseña de la cuenta DIRIGENTA y enviar el formulario «Entrar».
        # Ej.: dirigenta@ayni.org text field
        elem = page.get_by_role("textbox", name="Usuario o correo electrónico *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("dirigenta@ayni.org")
        
        # -> Completar el correo y la contraseña de la cuenta DIRIGENTA y enviar el formulario «Entrar».
        # •••••••• password field
        elem = page.get_by_role("textbox", name="Contraseña *")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Dirigenta1234!")
        
        # -> Completar el correo y la contraseña de la cuenta DIRIGENTA y enviar el formulario «Entrar».
        # Entrar button
        elem = page.get_by_role("button", name="Entrar")
        await elem.click(timeout=10000)
        
        # -> Abrir «Inventario PEPS» para iniciar el registro de una entrada de insumo.
        # Inventario PEPS link
        elem = page.get_by_role("link", name="Inventario PEPS")
        await elem.click(timeout=10000)
        
        # -> Open the “+ Registrar entrada” form and inspect the fields shown.
        # + Registrar entrada button
        elem = page.get_by_role("button", name="+ Registrar entrada")
        await elem.click(timeout=10000)
        
        # -> Select “Arroz Superior (kg)” in the Insumo field and then inspect the updated form.
        # Corrección QA (29/11/2026): el export usaba `select_option("")` (no existe
        # opción con valor vacío: el marcador es «Seleccione…» con value=0) y un
        # xpath absoluto. Se selecciona por etiqueta en el campo real #e-insumo.
        elem = page.locator("#e-insumo")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.select_option(label="Arroz Superior (kg)")
        
        # -> Completar la cantidad, fecha de vencimiento y motivo de la entrada de Arroz Superior.
        # Corrección QA (29/11/2026): el nombre accesible ahora es «Cantidad en kg *»
        # (función de unidades posterior a la corrida del 23/11); se usa el id real.
        # entrada_cantidad number field
        elem = page.locator("#e-cantidad")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("5")
        
        # -> Completar la cantidad, fecha de vencimiento y motivo de la entrada de Arroz Superior.
        # entrada_vencimiento date field
        elem = page.get_by_role("textbox", name="Fecha de vencimiento")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("2027-03-30")
        
        # -> Completar la cantidad, fecha de vencimiento y motivo de la entrada de Arroz Superior.
        # Ej.: Compra mensual text field
        elem = page.get_by_role("textbox", name="Motivo")
        await elem.wait_for(state="visible", timeout=10000)
        await elem.fill("Donaci\u00f3n de prueba")
        
        # -> Submit the “Registrar entrada” form and verify the Spanish confirmation and saved Arroz Superior entry in the inventory view.
        # Registrar entrada button
        elem = page.get_by_role("button", name="Registrar entrada", exact=True)
        await elem.click(timeout=10000)
        
        # --> Assertions to verify final state
        
        # --> Arroz Superior aparece en el inventario tras registrar la entrada.
        # Corrección QA (29/11/2026): el xpath absoluto tr[2]/td[1] dependía del
        # orden de filas al momento de exportar; se busca la tabla que contiene
        # el insumo, sin posiciones fijas.
        # Assert: Verifica que Arroz Superior aparece en el inventario.
        await expect(page.locator("table").filter(has_text="Arroz Superior").first).to_be_visible(timeout=15000), "Verifica que Arroz Superior aparece en el inventario."
        await asyncio.sleep(5)

    finally:
        if context:
            await context.close()
        if browser:
            await browser.close()
        if pw:
            await pw.stop()

asyncio.run(run_test())
    