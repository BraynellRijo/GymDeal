import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import { MemberFormPage } from './MemberFormPage.tsx';

afterEach(() => vi.unstubAllGlobals());
const setup = () => render(<MemoryRouter><MemberFormPage /></MemoryRouter>);
async function fill() {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Nombre completo'), 'Ana Pérez');
  await user.type(screen.getByLabelText('Documento de identidad'), '00100000000');
  await user.type(screen.getByLabelText('Correo electrónico'), 'ana@example.com');
  await user.type(screen.getByLabelText('Teléfono'), '8095550100');
  return user;
}
it('señala todos los obligatorios sin guardar', async () => {
  const fetch = vi.fn(); vi.stubGlobal('fetch', fetch); setup();
  await userEvent.click(screen.getByRole('button', {name: 'Registrar socio'}));
  expect(screen.getAllByText('Este campo es obligatorio.')).toHaveLength(4);
  expect(fetch).not.toHaveBeenCalled();
});
it.each([500, 0])('conserva los datos si falla el guardado (%i)', async status => {
  vi.stubGlobal('fetch', vi.fn().mockImplementation(() => status
    ? Promise.resolve(new Response('Error', {status}))
    : Promise.reject(new Error('offline'))));
  setup(); const user = await fill();
  await user.click(screen.getByRole('button', {name: 'Registrar socio'}));
  await screen.findByRole('alert');
  expect(screen.getByLabelText('Nombre completo')).toHaveValue('Ana Pérez');
  expect(screen.getByLabelText('Documento de identidad')).toHaveValue('00100000000');
  expect(screen.getByLabelText('Correo electrónico')).toHaveValue('ana@example.com');
  expect(screen.getByLabelText('Teléfono')).toHaveValue('8095550100');
});
it('muestra el enlace al perfil existente ante un duplicado', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify({
    error: {code: 'MEMBER_DUPLICATE',message:'Ya existe.',fields: {},
      existing: {id: 8, full_name: 'Ana Pérez',checkin_code:'ABC234'}}
  }),{status:409})));
  setup(); const user = await fill();
  await user.click(screen.getByRole('button', {name: 'Registrar socio'}));
  expect(await screen.findByRole('link',{name:'Ana Pérez'})).toHaveAttribute('href','/socios/8');
});
