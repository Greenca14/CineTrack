import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  followUser,
  getFeed,
  getFollowStatus,
  unfollowUser,
} from '../api'

export function useFeed(limit: number, offset: number) {
  return useQuery({
    queryKey: ['feed', limit, offset],
    queryFn: () => getFeed(limit, offset),
    placeholderData: (previousData) => previousData,
  })
}

export function useFollowStatus(username: string, enabled = true) {
  return useQuery({
    queryKey: ['follow-status', username],
    queryFn: () => getFollowStatus(username),
    enabled: enabled && username.length > 0,
    staleTime: 30_000,
  })
}

function invalidateSocialQueries(
  queryClient: ReturnType<typeof useQueryClient>,
  username: string,
) {
  void queryClient.invalidateQueries({ queryKey: ['follow-status', username] })
  void queryClient.invalidateQueries({ queryKey: ['profile', username] })
  void queryClient.invalidateQueries({ queryKey: ['feed'] })
}

export function useFollowUser() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: followUser,
    onSuccess: (_, username) => invalidateSocialQueries(queryClient, username),
  })
}

export function useUnfollowUser() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: unfollowUser,
    onSuccess: (_, username) => invalidateSocialQueries(queryClient, username),
  })
}
