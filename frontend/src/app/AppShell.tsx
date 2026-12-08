import { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import { useAuth } from '../shared/auth.tsx';
import { Icon, TrafficLight } from '../shared/icons.tsx';
import type { NavItem } from '../shared/module.ts';
import { currentTheme, toggleTheme } from '../shared/theme.ts';
import type { Theme } from '../shared/theme.ts';
import { Button } from '../shared/ui.tsx';

function ThemeButton() {
  const [theme, setTheme] = useState<Theme>(currentTheme);
  const next = theme === 'dark' ? 'claro' : 'oscuro';
  return (
    <Button variant="ghost" aria-label={`Cambiar a tema ${next}`} icon={theme === 'dark' ? 'sun' : 'moon'} onClick={() => setTheme(toggleTheme())}>
      Tema {next}
    </Button>
  );
}

const ROLE_LABEL = { DUENO: 'Dueño', RECEPCION: 'Recepción' } as const;

export function AppShell({ nav }: { nav: NavItem[] }) {
  const { me, signOut } = useAuth();
  const items = nav.filter((i) => !i.roles || (me && i.roles.includes(me.role)));
  return (
    <div className="app">
      <header className="mobilebar">
        <NavLink to="/" className="brand">
          <TrafficLight size="sm" />
          GymDeal
        </NavLink>
        <Button variant="ghost" icon="logout" onClick={signOut} aria-label="Cerrar sesión" />
      </header>
      <aside className="sidebar">
        <NavLink to="/" className="brand">
          <TrafficLight size="sm" />
          GymDeal
        </NavLink>
        <nav className="nav" aria-label="Principal">
          {items.map((i) => (
            <NavLink key={i.to} to={i.to} end={i.to === '/'}>
              <Icon name={i.icon} />
              {i.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-foot">
          {me && (
            <div className="who">
              <strong>{me.name}</strong>
              <small>
                {ROLE_LABEL[me.role]} en {me.gym_name}
              </small>
            </div>
          )}
          <ThemeButton />
          <Button variant="ghost" icon="logout" onClick={signOut}>
            Cerrar sesión
          </Button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}