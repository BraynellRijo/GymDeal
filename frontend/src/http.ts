export class HttpError extends Error {
  constructor(readonly status: number, message: string) {
    super(message)
  }
}

export async function apiFetch(path: string, options: RequestInit = {}): Promise<Response> {
  const base = new URL('/api/', window.location.origin)
  const url = new URL(path.replace(/^\/+/, ''), base)
  if (url.origin !== base.origin || !url.pathname.startsWith(base.pathname)) {
    throw new Error('La ruta debe pertenecer a la API')
  }

  const headers = new Headers(options.headers)
  const token = sessionStorage.getItem('access_token')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(url, { ...options, headers, redirect: 'error' })
  if (response.status === 401) {
    sessionStorage.removeItem('access_token')
    throw new HttpError(401, 'Inicia sesión para continuar')
  }
  if (response.status === 403) throw new HttpError(403, 'Permiso denegado')
  if (!response.ok) throw new HttpError(response.status, response.statusText)
  return response
}
