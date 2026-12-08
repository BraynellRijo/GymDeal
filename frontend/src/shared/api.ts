/** Error de la API (o fallo de red, con `network: true`). Formato: { error: { code, message, fields, ...extra } } */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public fields: Record<string, string> = {},
    public extra: Record<string, unknown> = {},
    public network = false,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

const TOKEN_KEY = 'gymdeal.token';
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY) ?? sessionStorage.getItem('access_token'),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => {
    localStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem('access_token');
  },
};

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  body?: unknown;
  idempotencyKey?: string;
  query?: Record<string, string | number | boolean | undefined | null>;
}

/** Cliente fetch. Ante un fallo de red lanza ApiError(network) sin tocar el formulario: se reintenta sin volver a escribir. */
export async function api<T = unknown>(path: string, opts: RequestOptions = {}): Promise<T> {
  const base = new URL('/api/', window.location.origin);
  const url = new URL(path.replace(/^\/+/, ''), base);
  if (url.origin !== base.origin || !url.pathname.startsWith(base.pathname)) {
    throw new ApiError(0, 'INVALID_PATH', 'La ruta debe pertenecer a la API.');
  }
  for (const [k, v] of Object.entries(opts.query ?? {})) {
    if (v !== undefined && v !== null && v !== '') url.searchParams.set(k, String(v));
  }
  const token = tokenStore.get();
  let res: Response;
  try {
    res = await fetch(url, {
      redirect: 'error',
      method: opts.method ?? (opts.body !== undefined ? 'POST' : 'GET'),
      headers: {
        ...(opts.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(opts.idempotencyKey ? { 'Idempotency-Key': opts.idempotencyKey } : {}),
      },
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new ApiError(0, 'NETWORK', 'No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.', {}, {}, true);
  }
  if (res.status === 401 && token && tokenStore.get() === token) tokenStore.clear();
  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    if (res.ok) throw new ApiError(res.status, 'INVALID_RESPONSE', 'Respuesta no válida del servidor.');
  }
  if (!res.ok) {
    const { code, message, fields, ...extra } = data?.error ?? {};
    const fallback: Record<number, string> = {
      401: 'Inicia sesión para continuar',
      403: 'Permiso denegado',
    };
    throw new ApiError(res.status, code ?? 'ERROR', message ?? fallback[res.status] ?? 'Ocurrió un error inesperado.', fields ?? {}, extra);
  }
  return data as T;
}
