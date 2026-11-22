import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getFilmCatalog, searchFilms } from '../api'

export function useFilmSearch(query: string, page: number) {
  return useQuery({
    queryKey: ['films', 'search', query, page],
    queryFn: () => searchFilms(query, page),
    enabled: query.length > 0,
    placeholderData: keepPreviousData,
    staleTime: 5 * 60 * 1000,
  })
}

export function useFilmCatalog(page: number, enabled: boolean) {
  return useQuery({
    queryKey: ['films', 'catalog', page],
    queryFn: () => getFilmCatalog(page),
    enabled,
    placeholderData: keepPreviousData,
    staleTime: 5 * 60 * 1000,
  })
}
