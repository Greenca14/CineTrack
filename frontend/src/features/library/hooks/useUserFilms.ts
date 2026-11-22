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
    }: {
      film: FilmSearchItem
      status: FilmStatus
      isFavorite?: boolean
    }) => addToLibrary(film, status, isFavorite),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['library'] })
      void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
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
      payload: { status?: FilmStatus; is_favorite?: boolean }
    }) => updateLibraryItem(userFilmId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['library'] })
      void queryClient.invalidateQueries({ queryKey: ['watchlist'] })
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
