import { http } from '../../shared/lib/http'

export type PublicProfile = {
  id: string
  username: string
  avatar_url: string | null
  bio: string | null
  created_at: string
  followers_count: number
  following_count: number
  total_films: number
}

export type UserStats = {
  total_films: number
  total_views: number
  average_rating: number | null
  top_genres: { name: string; count: number }[]
  rating_distribution: Record<string, number>
  heatmap: { date: string; count: number }[]
  monthly: { month: string; count: number }[]
}

export async function getPublicProfile(username: string) {
  const { data } = await http.get<PublicProfile>(
    `/users/${encodeURIComponent(username)}`,
  )
  return data
}

export async function getUserStats(username: string) {
  const { data } = await http.get<UserStats>(
    `/users/${encodeURIComponent(username)}/stats`,
  )
  return data
}

export async function getYearCard(year: number) {
  const { data } = await http.get<Blob>('/me/year-card', {
    params: { year },
    responseType: 'blob',
  })
  return data
}
