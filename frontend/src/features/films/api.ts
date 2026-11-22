import { http } from '../../shared/lib/http'

export type FilmSearchItem = {
  kinopoisk_id: number
  title: string
  original_title: string | null
  year: number | null
  year_end: number | null
  poster_url: string | null
  genres: string[]
  runtime: number | null
  description: string | null
  rating_kp: number | null
  rating_imdb: number | null
  is_series: boolean
  episodes: number | null
  episode_runtime: number | null
  countries: string[]
  age_rating: number | null
  votes_kp: number | null
  imdb_id: string | null
  slogan: string | null
}

export type FilmDetails = FilmSearchItem & {
  rating_mpaa: string | null
  backdrop_url: string | null
  budget: string | null
  fees_world: string | null
  premiere_world: string | null
  premiere_russia: string | null
  top250: number | null
  awards_count: number | null
  seasons_count: number | null
  directors: string[]
  actors: string[]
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

export async function getFilmDetails(kinopoiskId: number) {
  const { data } = await http.get<FilmDetails>(`/films/${kinopoiskId}`)
  return data
}
