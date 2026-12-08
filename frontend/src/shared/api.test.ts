import { afterEach, describe, expect, it, vi } from 'vitest';
import { api, ApiError } from './api.ts';

afterEach(() => vi.unstubAllGlobals());
const respond = (status: number, body: unknown) => vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status })));

describe('api', () => {
  it('convierte el error de la API en ApiError con campos y datos extra', async () => {
    respond(409, { error: { code: 'MEMBER_DUPLICATE', message: 'Ya existe.', fields: { document: 'Ya existe.' }, existing: { id: 7 } } });
    const e = await api('/members', { body: {} }).catch((x: ApiError) => x);
    expect(e).toBeInstanceOf(ApiError);
    expect(e).toMatchObject({ status: 409, code: 'MEMBER_DUPLICATE', fields: { document: 'Ya existe.' }, extra: { existing: { id: 7 } } });
  });

  it('un fallo de red se marca como network para poder reintentar', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('fail')));
    await expect(api('/health')).rejects.toMatchObject({ network: true, code: 'NETWORK' });
  });

  it('envía el token guardado', async () => {
    localStorage.setItem('gymdeal.token', 'abc');
    respond(200, {});
    await api('/auth/me');
    const init = (fetch as ReturnType<typeof vi.fn>).mock.calls[0]![1] as RequestInit;
    expect((init.headers as Record<string, string>).Authorization).toBe('Bearer abc');
  });
});

it.each([401, 403])('gestiona el estado %i y la sesión', async status => {
  localStorage.setItem('gymdeal.token', 'activo');
  respond(status, {});
  await expect(api('/auth/me')).rejects.toMatchObject({ status });
  expect(localStorage.getItem('gymdeal.token')).toBe(status === 401 ? null : 'activo');
});

it('rechaza destinos externos antes de enviar el token', async () => {
  vi.stubGlobal('fetch', vi.fn());
  await expect(api('https://otro.example/')).rejects.toMatchObject({ code: 'INVALID_PATH' });
  expect(fetch).not.toHaveBeenCalled();
});

it('acepta una sesión previa y conserva el estado HTTP ante una respuesta de texto', async () => {
  localStorage.clear();
  sessionStorage.setItem('access_token', 'anterior');
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('Sin acceso', {status: 401})));
  await expect(api('/auth/me')).rejects.toMatchObject({ status: 401 });
  expect(sessionStorage.getItem('access_token')).toBeNull();
  const init = vi.mocked(fetch).mock.calls[0]![1]!;
  expect(new Headers(init.headers).get('Authorization')).toBe('Bearer anterior');
});
