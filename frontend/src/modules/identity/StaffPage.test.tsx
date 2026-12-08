import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, expect, it, vi } from 'vitest';
import { StaffPage } from './StaffPage.tsx';

const identity = vi.hoisted(() => ({ me: { role: 'DUENO' } }));
vi.mock('../../shared/auth.tsx', () => ({ useAuth: () => identity }));
afterEach(() => { vi.unstubAllGlobals(); identity.me.role = 'DUENO'; });

it('oculta la gestión a recepción y evita consultas de personal', () => {
  identity.me.role = 'RECEPCION';
  const fetch = vi.fn();
  vi.stubGlobal('fetch', fetch);
  render(<StaffPage />);
  expect(screen.getByRole('alert')).toHaveTextContent('No tienes permiso');
  expect(screen.queryByRole('button', { name: 'Crear recepcionista' })).toBeNull();
  expect(fetch).not.toHaveBeenCalled();
});

it('conserva el formulario ante un correo duplicado', async () => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation((_url, options) =>
    Promise.resolve(options.method === 'POST'
      ? new Response(JSON.stringify({error: {code: 'EMAIL_IN_USE',
          message: 'Este correo ya está en uso.', fields: {email: 'Este correo ya está en uso.'}}}), {status: 409})
      : new Response('[]'))));
  const user = userEvent.setup();
  render(<StaffPage />);
  await user.type(screen.getByLabelText('Nombre'), 'Ana');
  await user.type(screen.getByLabelText('Correo'), 'ana@example.com');
  await user.type(screen.getByLabelText('Contraseña temporal'), 'Temporal123');
  await user.click(screen.getByRole('button', {name: 'Crear recepcionista'}));
  expect(await screen.findByText('Este correo ya está en uso.', {selector: 'small'})).toBeInTheDocument();
  expect(screen.getByLabelText('Nombre')).toHaveValue('Ana');
  expect(screen.getByLabelText('Correo')).toHaveValue('ana@example.com');
});
