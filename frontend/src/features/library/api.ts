import { http } from '../../shared/lib/http'
import type { FilmSearchItem } from '../films/api'

export type FilmStatus =
  | 'not_watched'
  | 'planned'
  | 'watching'
  | 'watched'
  | 'on_hold'
  | 'dropped'

export type LibrarySort = 'recent' | 'title' | 'status'

export type UserFilm = {
  id: string
  film: FilmSearchItem
  status: FilmStatus
  is_favorite: boolean
  created_at: string
  updated_at: string
}

export type UserFilmListResponse = {
  results: UserFilm[]
  total: number
  limit: number
  offset: number
}

export type LibraryFilters = {
  limit: number
  offset: number
  status?: FilmStatus
  sort_by?: LibrarySort
}

export async function getLibrary(filters: LibraryFilters) {
  const { data } = await http.get<UserFilmListResponse>('/library', {
    params: filters,
  })
  return data
}

export async function getWatchlist(filters: LibraryFilters) {
  const { data } = await http.get<UserFilmListResponse>('/watchlist', {
    params: filters,
  })
  return data
}

export async function addToWatchlist(film: FilmSearchItem) {
  const { data } = await http.post<UserFilm>('/watchlist', { film })
  return data
}

export async function addToLibrary(
  film: FilmSearchItem,
  status: FilmStatus = 'planned',
  isFavorite = false,
  watchedAt?: string,
) {
  const { data } = await http.post<UserFilm>('/library', {
    film,
    status,
    is_favorite: isFavorite,
    ...(status === 'watched' ? { watched_at: watchedAt } : {}),
  })
  return data
}

export async function updateLibraryItem(
  userFilmId: string,
  payload: {
    status?: FilmStatus
    is_favorite?: boolean
    watched_at?: string
  },
) {
  const { data } = await http.patch<UserFilm>(
    `/library/${userFilmId}`,
    payload,
  )
  return data
}

export async function removeLibraryItem(userFilmId: string) {
  await http.delete(`/library/${userFilmId}`)
}
