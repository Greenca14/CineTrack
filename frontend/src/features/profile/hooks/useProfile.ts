import { useMutation, useQuery } from '@tanstack/react-query'
import { getPublicProfile, getUserStats, getYearCard } from '../api'

export function usePublicProfile(username: string) {
  return useQuery({
    queryKey: ['profile', username],
    queryFn: () => getPublicProfile(username),
    enabled: username.length > 0,
    staleTime: 60_000,
  })
}

export function useUserStats(username: string) {
  return useQuery({
    queryKey: ['profile', username, 'stats'],
    queryFn: () => getUserStats(username),
    enabled: username.length > 0,
    staleTime: 60_000,
  })
}

export function useYearCard() {
  return useMutation({
    mutationFn: (year: number) => getYearCard(year),
  })
}
