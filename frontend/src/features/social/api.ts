import { http } from '../../shared/lib/http'
import type { DiaryEntry } from '../diary/api'

export type FeedItem = {
  username: string
  entry: DiaryEntry
}

export type FeedResponse = {
  results: FeedItem[]
  limit: number
  offset: number
}

export type FollowStatus = {
  username: string
  is_following: boolean
}

export async function getFeed(limit: number, offset: number) {
  const { data } = await http.get<FeedResponse>('/feed', {
    params: { limit, offset },
  })
  return data
}

export async function getFollowStatus(username: string) {
  const { data } = await http.get<FollowStatus>(
    `/users/${encodeURIComponent(username)}/follow`,
  )
  return data
}

export async function followUser(username: string) {
  await http.post(`/users/${encodeURIComponent(username)}/follow`)
}

export async function unfollowUser(username: string) {
  await http.delete(`/users/${encodeURIComponent(username)}/follow`)
}
