import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { MembersPage } from './MembersPage.tsx';

afterEach(() => vi.unstubAllGlobals());
const member = (over = {}) => ({ id: 1, full_name: 'José Pérez', document: '001-0000000-0', email: 'j@m.com', phone: '809-555-1234', checkin_code: 'K7M3QX', membership_expires_at: null, status: 'ROJO', days_remaining: null, plan_name: null, created_at: '2026-12-01T12:00:00Z', ...over });
const mockApi = (items: unknown[]) => vi.stubGlobal('fetch', vi.fn().mockImplementation(() => Promise.resolve(new Response(JSON.stringify({ items, total: items.length })))));
const setup = () => render(<MemoryRouter><MembersPage /></MemoryRouter>);

describe('MembersPage (HU-04)', () => {
  it('lista socios con su código y estado', async () => {
    mockApi([member(), member({ id: 2, full_name: 'Ana Lugo', status: 'VERDE', days_remaining: 20, membership_expires_at: '2026-12-25T03:59:59Z', checkin_code: 'ABC234' })]);
    setup();
    expect(await screen.findByText('José Pérez')).toBeInTheDocument();
    expect(screen.getByText('Código K7M3QX')).toBeInTheDocument();
    expect(screen.getByText('Sin pagos registrados')).toBeInTheDocument();
    expect(screen.getByText('Faltan 20 días')).toBeInTheDocument();
    expect(screen.getByText('2 socios')).toBeInTheDocument();
  });

  it('sin socios invita a registrar el primero', async () => {
    mockApi([]);
    setup();
    expect(await screen.findByText('Aún no tienes socios')).toBeInTheDocument();
  });

  it('una búsqueda sin resultados ofrece registrar uno nuevo', async () => {
    mockApi([]);
    setup();
    await screen.findByText('Aún no tienes socios');
    await userEvent.type(screen.getByLabelText('Buscar socios'), 'zzzz');
    expect(await screen.findByText('No se encontraron socios')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Registrar nuevo socio' })).toHaveAttribute('href', '/socios/nuevo');
  });
});
