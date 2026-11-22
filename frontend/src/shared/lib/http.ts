import axios, {
  type AxiosError,
  type InternalAxiosRequestConfig,
} from 'axios'

const apiBaseUrl = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export const http = axios.create({
  baseURL: apiBaseUrl,
  timeout: 25_000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

const refreshHttp = axios.create({
  baseURL: apiBaseUrl,
  timeout: 25_000,
  withCredentials: true,
})

let accessToken: string | null = null
let refreshRequest: Promise<string> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

http.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const request = error.config
    const requestUrl = request?.url ?? ''
    const isAuthRequest = /^\/auth\/(login|register|refresh|logout)/.test(
      requestUrl,
    )

    if (
      error.response?.status !== 401 ||
      !request ||
      request._retry ||
      isAuthRequest
    ) {
      return Promise.reject(error)
    }

    request._retry = true

    try {
      refreshRequest ??= refreshHttp
        .post<{ access_token: string }>('/auth/refresh')
        .then(({ data }) => {
          setAccessToken(data.access_token)
          return data.access_token
        })
        .finally(() => {
          refreshRequest = null
        })

      const token = await refreshRequest
      request.headers.Authorization = `Bearer ${token}`
      return http(request)
    } catch (refreshError) {
      setAccessToken(null)
      window.dispatchEvent(new Event('cinetrack:session-expired'))
      return Promise.reject(refreshError)
    }
  },
)

declare module 'axios' {
  interface InternalAxiosRequestConfig {
    _retry?: boolean
  }
}
