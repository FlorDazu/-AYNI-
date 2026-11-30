import { Routes } from '@angular/router';
import { authGuard, roleGuard } from './core/auth/auth.guard';
import { AUTH_ROUTES } from './features/auth/auth.routes';
import { PUBLICO_ROUTES } from './features/publico/publico.routes';
import { PanelLayout } from './shared/layouts/panel/panel.layout';
import { PublicoLayout } from './shared/layouts/publico/publico.layout';

/**
 * Rutas principales de la aplicación.
 *
 * Cada feature define sus propias rutas (`features/<feature>/<feature>.routes.ts`).
 * Todas las pantallas se cargan de forma diferida (lazy loading): el bundle
 * inicial solo trae el armazón y cada vista baja su propio chunk al navegar.
 * Los paneles privados además cargan su archivo de rutas con `loadChildren`.
 */
export const routes: Routes = [
  // Portal público + autenticación (mismo armazón con cabecera y pie)
  {
    path: '',
    component: PublicoLayout,
    children: [...PUBLICO_ROUTES, ...AUTH_ROUTES],
  },

  // Panel de la dirigenta
  {
    path: 'panel',
    component: PanelLayout,
    canActivate: [authGuard, roleGuard],
    data: { roles: ['DIRIGENTA'] },
    loadChildren: () => import('./features/panel/panel.routes').then((m) => m.PANEL_ROUTES),
  },

  // Panel del administrador
  {
    path: 'admin',
    component: PanelLayout,
    canActivate: [authGuard, roleGuard],
    data: { roles: ['ADMIN'] },
    loadChildren: () => import('./features/admin/admin.routes').then((m) => m.ADMIN_ROUTES),
  },

  { path: '**', redirectTo: '' },
];
