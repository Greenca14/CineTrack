import { http } from '../../shared/lib/http'

export type FilmSearchItem = {
  kinopoisk_id: number
  title: string
  original_title: string | null
  year: number | null
  poster_url: string | null
  genres: string[]
  runtime: number | null
  description: string | null
  rating_kp: number | null
  rating_imdb: number | null
}

export type FilmSearchResponse = {
  results: FilmSearchItem[]
  total_pages: number
  source: 'poiskkino' | 'cache'
}

export async function searchFilms(query: string, page: number) {
  const { data } = await http.get<FilmSearchResponse>('/films/search', {
    params: { q: query, page },
  })
  return data
}

export async function getFilmCatalog(page: number) {
  const { data } = await http.get<FilmSearchResponse>('/films/catalog', {
    params: { page },
  })
  return data
}
