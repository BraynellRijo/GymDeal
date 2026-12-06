import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { RegisterPage, validate } from './RegisterPage.tsx';

afterEach(() => vi.unstubAllGlobals());
const setup = () => render(<MemoryRouter><RegisterPage /></MemoryRouter>);
const fill = async (u: ReturnType<typeof userEvent.setup>) => {
  await u.type(screen.getByLabelText('Nombre del gimnasio'), 'Power Gym');
  await u.type(screen.getByLabelText('Tu nombre completo'), 'Marta Peña');
  await u.type(screen.getByLabelText('Correo electrónico'), 'marta@gym.com');
  await u.type(screen.getByLabelText('Teléfono'), '809-555-1234');
  await u.type(screen.getByLabelText('Contraseña'), 'Segura123');
};

describe('RegisterPage (HU-01)', () => {
  it('señala cada campo obligatorio sin llamar a la API', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    setup();
    await userEvent.click(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(screen.getAllByText('Este campo es obligatorio.')).toHaveLength(5);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('muestra los requisitos de la contraseña y cuáles ya se cumplen', async () => {
    setup();
    await userEvent.type(screen.getByLabelText('Contraseña'), 'abcdefgh');
    expect(screen.getByText('Mínimo 8 caracteres')).toHaveClass('ok');
    expect(screen.getByText('Una letra mayúscula')).not.toHaveClass('ok');
  });

  it('pide revisar el correo tras registrarse', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({ email: 'marta@gym.com', message: 'ok' }), { status: 201 })));
    const u = userEvent.setup();
    setup();
    await fill(u);
    await u.click(screen.getByRole('button', { name: 'Crear cuenta' }));
    expect(await screen.findByText('Revisa tu correo')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Reenviar enlace' })).toBeInTheDocument();
  });

  it('muestra el correo duplicado en su campo y conserva lo escrito', async () => {
    const body = { error: { code: 'EMAIL_IN_USE', message: 'x', fields: { email: 'Este correo ya está en uso.' } } };
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status: 409 })));
    const u = userEvent.setup();
    setup();
    await fill(u);
    await u.click(screen.getByRole('button', { name: 'Crear cuenta' }));
    await waitFor(() => expect(screen.getByText('Este correo ya está en uso.')).toBeInTheDocument());
    expect(screen.getByLabelText('Nombre del gimnasio')).toHaveValue('Power Gym');
  });

  it('validate rechaza teléfono y correo con formato inválido', () => {
    const e = validate({ gym_name: 'a', full_name: 'a', email: 'juan@', phone: '80x', password: 'Segura123' });
    expect(e.email).toBeTruthy();
    expect(e.phone).toBeTruthy();
    expect(e.password).toBeUndefined();
  });
});
