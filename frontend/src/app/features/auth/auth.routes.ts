import { Routes } from '@angular/router';

/**
 * Rutas de autenticación: inicio de sesión y creación de cuenta de dirigenta.
 * Se montan dentro de `PublicoLayout` desde `app.routes.ts`.
 */
export const AUTH_ROUTES: Routes = [
  {
    path: 'login',
    loadComponent: () => import('./pages/login/login').then((m) => m.Login),
    title: 'Iniciar sesión · AYNI',
  },
  {
    path: 'registro',
    loadComponent: () => import('./pages/registro/registro').then((m) => m.Registro),
    title: 'Crear cuenta de dirigenta · AYNI',
  },
];
