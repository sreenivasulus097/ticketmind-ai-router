import { useQuery } from '@tanstack/react-query'
import { dashboardService } from '../services/dashboardService'

const defaultQueryOptions = {
  retry: 3,
  retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),
  networkMode: 'online',
  throwOnError: false,
}

export function useDashboardOverview() {
  return useQuery({
    queryKey: ['dashboard', 'overview'],
    queryFn: dashboardService.getOverview,
    refetchInterval: 30000,
    staleTime: 10000,
    ...defaultQueryOptions
  })
}

export function useDashboardRouting() {
  return useQuery({
    queryKey: ['dashboard', 'routing'],
    queryFn: dashboardService.getRouting,
    refetchInterval: 30000,
    staleTime: 10000,
    ...defaultQueryOptions
  })
}

export function useDashboardAiPerformance() {
  return useQuery({
    queryKey: ['dashboard', 'ai-performance'],
    queryFn: dashboardService.getAiPerformance,
    refetchInterval: 60000,
    staleTime: 20000,
    ...defaultQueryOptions
  })
}

export function useDashboardAgentPerformance() {
  return useQuery({
    queryKey: ['dashboard', 'agent-performance'],
    queryFn: dashboardService.getAgentPerformance,
    refetchInterval: 60000,
    staleTime: 20000,
    ...defaultQueryOptions
  })
}
