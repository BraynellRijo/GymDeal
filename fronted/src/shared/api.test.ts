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
