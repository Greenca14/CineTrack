import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  addToLibrary,
  addToWatchlist,
  getLibrary,
  getWatchlist,
  removeLibraryItem,
  updateLibraryItem,
  type FilmStatus,
  type LibraryFilters,
} from '../api'
import type { FilmSearchItem } from '../../films/api'

export function useLibrary(filters: LibraryFilters) {
  return useQuery({
    queryKey: ['library', filters],
    queryFn: () => getLibrary(filters),
    placeholderData: (previousData) => previousData,
  })
}

export function useWatchlist(filters: LibraryFilters) {
  return useQuery({
    queryKey: ['watchlist', filters],
    queryFn: () => getWatchlist(filters),
    placeholderData: (previousData) => previousData,
  })
}

export function useAddToWatchlist() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (film: FilmSearchItem) => addToWatchlist(film),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
      void queryClient.invalidateQueries({ queryKey: ['library'] })
    },
  })
}

export function useAddToLibrary() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      film,
      status,
      isFavorite,
      watchedAt,
    }: {
      film: FilmSearchItem
      status: FilmStatus
      isFavorite?: boolean
      watchedAt?: string
    }) => addToLibrary(film, status, isFavorite, watchedAt),
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({ queryKey: ['library'] })
      void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
      if (variables.status === 'watched') {
        void queryClient.invalidateQueries({ queryKey: ['entries'] })
      }
    },
  })
}

export function useUpdateLibraryItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      userFilmId,
      payload,
    }: {
      userFilmId: string
      payload: {
        status?: FilmStatus
        is_favorite?: boolean
        watched_at?: string
      }
    }) => updateLibraryItem(userFilmId, payload),
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({ queryKey: ['library'] })
      void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
      if (variables.payload.status === 'watched') {
        void queryClient.invalidateQueries({ queryKey: ['entries'] })
      }
    },
  })
}

export function useRemoveLibraryItem() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (userFilmId: string) => removeLibraryItem(userFilmId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['library'] })
      void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
    },
  })
}
