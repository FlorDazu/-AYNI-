/**
 * Ayudas para formularios largos (registro de olla y de cuenta).
 *
 * Cuando una validación falla, el mensaje se muestra junto al botón de envío
 * y el campo con el problema queda resaltado en rojo, así la persona ve qué
 * debe corregir aunque haya hecho scroll hasta el final del formulario.
 */

const CLASE_INVALIDA = 'invalida';

/** Resalta el campo `idCampo` y lleva la vista al mensaje de error del formulario. */
export function marcarCampoInvalido(idCampo: string | null): void {
  // Se espera un ciclo para que Angular pinte el mensaje de error antes de moverse.
  setTimeout(() => {
    document.querySelectorAll(`.${CLASE_INVALIDA}`).forEach((el) => el.classList.remove(CLASE_INVALIDA));

    const campo = idCampo ? (document.getElementById(idCampo) as HTMLElement | null) : null;
    if (campo) {
      campo.classList.add(CLASE_INVALIDA);
      campo.setAttribute('aria-invalid', 'true');
      const limpiar = () => {
        campo.classList.remove(CLASE_INVALIDA);
        campo.removeAttribute('aria-invalid');
      };
      campo.addEventListener('input', limpiar, { once: true });
      campo.addEventListener('change', limpiar, { once: true });
    }

    const mensaje = document.querySelector('.error-form');
    if (campo) {
      campo.scrollIntoView({ behavior: 'smooth', block: 'center' });
      campo.focus({ preventScroll: true });
    } else {
      mensaje?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  });
}
