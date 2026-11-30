import { Routes } from '@angular/router';

/**
 * Rutas del panel de la dirigenta (rol DIRIGENTA).
 * `app.routes.ts` las carga de forma diferida bajo `/panel`, dentro de
 * `PanelLayout` y protegidas por `authGuard` + `roleGuard`.
 */
export const PANEL_ROUTES: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'mi-olla' },
  {
    path: 'mi-olla',
    loadComponent: () => import('./pages/mi-olla/mi-olla').then((m) => m.MiOlla),
    title: 'Mi olla · AYNI',
  },
  {
    path: 'inventario',
    loadComponent: () => import('./pages/inventario/inventario').then((m) => m.Inventario),
    title: 'Inventario PEPS · AYNI',
  },
  {
    path: 'donaciones',
    loadComponent: () => import('./pages/donaciones/donaciones').then((m) => m.Donaciones),
    title: 'Donantes y donaciones · AYNI',
  },
  {
    path: 'recetas',
    loadComponent: () => import('./pages/recetas/recetas').then((m) => m.Recetas),
    title: 'Recetas y despacho · AYNI',
  },
  {
    path: 'reportes',
    loadComponent: () => import('./pages/reportes/reportes').then((m) => m.Reportes),
    title: 'Kardex y reportes · AYNI',
  },
];
