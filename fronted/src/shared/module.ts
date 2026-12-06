import type { RouteObject } from 'react-router-dom';
import type { IconName } from './icons.tsx';

export type Role = 'DUENO' | 'RECEPCION';

export interface NavItem {
  to: string;
  label: string;
  icon: IconName;
  roles?: Role[]; // sin `roles`: lo ven todos los usuarios con sesión
}

/**
 * Cada historia agrega un módulo (carpeta en src/modules) y lo registra en app/App.tsx.
 *  - routes:       pantallas con sesión iniciada (dentro del menú lateral)
 *  - publicRoutes: pantallas solo para visitantes (login, registro)
 *  - openRoutes:   pantallas accesibles con o sin sesión (verificación de correo)
 */
export interface ClientModule {
  routes?: RouteObject[];
  publicRoutes?: RouteObject[];
  openRoutes?: RouteObject[];
  nav?: NavItem[];
}