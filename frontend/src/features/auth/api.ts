import { http } from '../../shared/lib/http'

export type AuthToken = {
  access_token: string
  token_type: 'bearer'
}

export type PublicUser = {
  id: string
  email: string
  username: string
}

export type LoginPayload = {
  email: string
  password: string
}

export type RegisterPayload = LoginPayload & {
  username: string
}

export async function login(payload: LoginPayload) {
  const { data } = await http.post<AuthToken>('/auth/login', payload)
  return data
}

export async function register(payload: RegisterPayload) {
  const { data } = await http.post<PublicUser>('/auth/register', payload)
  return data
}

export async function me() {
  const { data } = await http.get<PublicUser>('/auth/me')
  return data
}

export async function refresh() {
  refreshRequest ??= http
    .post<AuthToken>('/auth/refresh')
    .then(({ data }) => data)
    .finally(() => {
      refreshRequest = null
    })
  return refreshRequest
}

export async function logout() {
  await http.post('/auth/logout')
}

let refreshRequest: Promise<AuthToken> | null = null
