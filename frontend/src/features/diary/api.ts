import { http } from '../../shared/lib/http'
import type { FilmSearchItem } from '../films/api'

export type DiaryEntry = {
  id: string
  film: FilmSearchItem
  rating: number | null
  review: string | null
  watched_at: string
  is_rewatch: boolean
}

export type DiaryListResponse = {
  results: DiaryEntry[]
  total: number
  limit: number
  offset: number
}

export type DiaryFilters = {
  watched_from?: string
  watched_to?: string
  limit: number
  offset: number
}

export type EntryPayload = {
  film: FilmSearchItem
  rating: number | null
  review: string | null
  watched_at: string
  is_rewatch: boolean
}

export type EntryUpdatePayload = Omit<EntryPayload, 'film'>

export async function getEntries(filters: DiaryFilters) {
  const { data } = await http.get<DiaryListResponse>('/entries', {
    params: filters,
  })
  return data
}

export async function createEntry(payload: EntryPayload) {
  const { data } = await http.post<DiaryEntry>('/entries', payload)
  return data
}

export async function updateEntry(
  entryId: string,
  payload: EntryUpdatePayload,
) {
  const { data } = await http.patch<DiaryEntry>(`/entries/${entryId}`, payload)
  return data
}

export async function deleteEntry(entryId: string) {
  await http.delete(`/entries/${entryId}`)
}
