import { Routes } from '@angular/router';

/**
 * Rutas del panel del administrador (rol ADMIN).
 * `app.routes.ts` las carga de forma diferida bajo `/admin`, dentro de
 * `PanelLayout` y protegidas por `authGuard` + `roleGuard`.
 */
export const ADMIN_ROUTES: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'ollas' },
  {
    path: 'ollas',
    loadComponent: () => import('./pages/ollas-admin/ollas-admin').then((m) => m.OllasAdmin),
    title: 'Gestión de ollas · AYNI',
  },
  {
    path: 'usuarios',
    loadComponent: () =>
      import('./pages/usuarios-admin/usuarios-admin').then((m) => m.UsuariosAdmin),
    title: 'Gestión de usuarios · AYNI',
  },
  {
    path: 'auditoria',
    loadComponent: () => import('./pages/auditoria/auditoria').then((m) => m.Auditoria),
    title: 'Auditoría por olla · AYNI',
  },
];
