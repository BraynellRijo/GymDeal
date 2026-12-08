import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import { ChangePasswordPage } from './ChangePasswordPage.tsx';

const signOut = vi.hoisted(() => vi.fn());
vi.mock('../../shared/auth.tsx', () => ({ useAuth: () => ({ signOut }) }));
afterEach(() => { vi.unstubAllGlobals(); signOut.mockReset(); });

it('conserva la contraseña escrita si falla el servidor', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')));
  const user = userEvent.setup();
  render(<MemoryRouter><ChangePasswordPage /></MemoryRouter>);
  await user.type(screen.getByLabelText('Contraseña actual'), 'Temporal123');
  await user.type(screen.getByLabelText('Contraseña nueva'), 'NuevaClave123');
  await user.click(screen.getByRole('button', {name: 'Guardar contraseña'}));
  expect(await screen.findByRole('alert')).toHaveTextContent('No se pudo conectar');
  expect(screen.getByLabelText('Contraseña nueva')).toHaveValue('NuevaClave123');
  expect(signOut).not.toHaveBeenCalled();
});

it('cierra la sesión después de guardar la contraseña', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}')));
  const user = userEvent.setup();
  render(<MemoryRouter><ChangePasswordPage /></MemoryRouter>);
  await user.type(screen.getByLabelText('Contraseña actual'), 'Temporal123');
  await user.type(screen.getByLabelText('Contraseña nueva'), 'NuevaClave123');
  await user.click(screen.getByRole('button', {name: 'Guardar contraseña'}));
  expect(signOut).toHaveBeenCalledOnce();
});
