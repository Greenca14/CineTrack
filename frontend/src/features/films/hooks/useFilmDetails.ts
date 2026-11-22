import { useQuery } from '@tanstack/react-query'
import { getFilmDetails } from '../api'

export function useFilmDetails(kinopoiskId: number) {
  return useQuery({
    queryKey: ['films', 'details', kinopoiskId],
    queryFn: () => getFilmDetails(kinopoiskId),
    enabled: kinopoiskId > 0,
    staleTime: 10 * 60 * 1000,
  })
}
