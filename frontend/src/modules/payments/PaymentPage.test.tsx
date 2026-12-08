import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import { PaymentPage } from './PaymentPage.tsx';

vi.mock('../../shared/auth.tsx', () => ({ useAuth: () => ({ me: { role: 'DUENO' } }) }));
afterEach(() => vi.unstubAllGlobals());

it('conserva la clave y los datos al reintentar y evita envíos simultáneos', async () => {
  const requests: RequestInit[] = [];
  let failFirst: (reason: Error) => void = () => undefined;
  const delayed = new Promise<Response>((_, reject) => { failFirst = reject; });
  const member = { id: 1, full_name: 'Rosa Pérez', document: '001-01', status: 'VERDE' };
  vi.stubGlobal('fetch', vi.fn((url: URL, options: RequestInit) => {
    if (url.pathname === '/api/plans') return Promise.resolve(Response.json([
      { id: 5, name: 'Mensual', duration_days: 30, price: '950.50' },
    ]));
    if (url.pathname === '/api/members') return Promise.resolve(Response.json({ items: [member] }));
    if (url.pathname === '/api/members/1') return Promise.resolve(Response.json(member));
    requests.push(options);
    if (requests.length === 1) return delayed;
    return Promise.resolve(Response.json({
      id: 9, member_id: 1, valid_through: '2026-12-30', receipt_status: 'NO_ENVIADO',
    }, { status: 201 }));
  }));

  const user = userEvent.setup();
  render(<MemoryRouter><PaymentPage /></MemoryRouter>);
  await screen.findByRole('option', { name: 'Mensual · 30 días' });
  await user.selectOptions(screen.getByLabelText('Socio'), '1');
  await user.selectOptions(screen.getByLabelText('Plan'), '5');
  expect(screen.getByLabelText('Monto')).toHaveAttribute('readonly');
  await user.selectOptions(screen.getByLabelText('Método de pago'), 'TRANSFERENCIA');
  await user.type(screen.getByLabelText('Referencia o banco'), 'Banco 123');
  const confirm = screen.getByRole('button', { name: 'Confirmar pago' });
  const form = confirm.closest('form')!;
  fireEvent.submit(form);
  fireEvent.submit(form);
  expect(requests).toHaveLength(1);
  expect(screen.getByRole('button', { name: 'Procesando…' })).toBeDisabled();

  await act(async () => { failFirst(new Error('offline')); });
  expect(screen.getByRole('alert')).toHaveTextContent('No se pudo conectar');
  expect(screen.getByLabelText('Referencia o banco')).toHaveValue('Banco 123');
  await user.click(screen.getByRole('button', { name: 'Confirmar pago' }));
  await screen.findByRole('heading', { name: 'Pago registrado' });
  expect(requests).toHaveLength(2);
  const key = new Headers(requests[0].headers).get('Idempotency-Key');
  expect(key).toBeTruthy();
  expect(new Headers(requests[1].headers).get('Idempotency-Key')).toBe(key);
  expect(requests[1].body).toBe(requests[0].body);
  expect(screen.getByText(/el comprobante no pudo enviarse/i)).toBeInTheDocument();
});
