import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { apiFetch } from './http'

const request = vi.fn<typeof fetch>()
const removeItem = vi.fn()

beforeEach(() => {
  vi.stubGlobal('window', { location: { origin: 'https://gym.test' } })
  vi.stubGlobal('sessionStorage', { getItem: () => 'token-de-prueba', removeItem })
  vi.stubGlobal('fetch', request)
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.resetAllMocks()
})

it('adjunta el token a la petición de la API', async () => {
  request.mockResolvedValue(new Response())
  await apiFetch('/health')
  const [url, options] = request.mock.calls[0]
  expect(String(url)).toBe('https://gym.test/api/health')
  expect(new Headers(options?.headers).get('Authorization')).toBe('Bearer token-de-prueba')
})

it.each([401, 403])('trata la respuesta %i', async status => {
  request.mockResolvedValue(new Response(null, { status }))
  await expect(apiFetch('/socios')).rejects.toMatchObject({ status })
  expect(removeItem).toHaveBeenCalledTimes(status === 401 ? 1 : 0)
})

it('rechaza destinos externos antes de enviar el token', async () => {
  await expect(apiFetch('https://otro.test/')).rejects.toThrow()
  expect(request).not.toHaveBeenCalled()
})
