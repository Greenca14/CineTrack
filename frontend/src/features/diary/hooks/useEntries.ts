import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  createEntry,
  deleteEntry,
  getEntries,
  updateEntry,
  type DiaryFilters,
  type EntryPayload,
  type EntryUpdatePayload,
} from '../api'

export function useEntries(filters: DiaryFilters) {
  return useQuery({
    queryKey: ['entries', filters],
    queryFn: () => getEntries(filters),
    placeholderData: (previousData) => previousData,
  })
}

export function useCreateEntry() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: EntryPayload) => createEntry(payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['entries'] }),
  })
}

export function useUpdateEntry() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      entryId,
      payload,
    }: {
      entryId: string
      payload: EntryUpdatePayload
    }) => updateEntry(entryId, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['entries'] }),
  })
}

export function useDeleteEntry() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (entryId: string) => deleteEntry(entryId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['entries'] }),
  })
}
