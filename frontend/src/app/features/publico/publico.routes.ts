import { Routes } from '@angular/router';

/**
 * Rutas del portal público (sin sesión).
 * Se montan dentro de `PublicoLayout` desde `app.routes.ts`.
 */
export const PUBLICO_ROUTES: Routes = [
  {
    path: '',
    loadComponent: () => import('./pages/landing/landing').then((m) => m.Landing),
    title: 'AYNI · Ollas comunes',
  },
  {
    path: 'nosotros',
    loadComponent: () => import('./pages/nosotros/nosotros').then((m) => m.Nosotros),
    title: 'Nosotros · AYNI',
  },
  {
    path: 'ollas',
    loadComponent: () => import('./pages/ollas/ollas').then((m) => m.DirectorioOllas),
    title: 'Ollas comunes · AYNI',
  },
  {
    path: 'ollas/:id',
    loadComponent: () => import('./pages/olla-detalle/olla-detalle').then((m) => m.OllaDetalle),
    title: 'Ficha de olla · AYNI',
  },
  {
    path: 'registrar-olla',
    loadComponent: () =>
      import('./pages/registro-publico/registro-publico').then((m) => m.RegistroPublico),
    title: 'Registrar olla · AYNI',
  },
  {
    path: 'contactanos',
    loadComponent: () => import('./pages/contactanos/contactanos').then((m) => m.Contactanos),
    title: 'Contáctanos · AYNI',
  },
];
