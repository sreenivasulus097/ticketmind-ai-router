import { useQuery } from '@tanstack/react-query'
import { ticketService } from '../services/ticketService'

export function useTickets(filters = {}) {
  return useQuery({
    queryKey: ['tickets', filters],
    queryFn: () => ticketService.getTickets(filters),
    refetchInterval: 30000,
    staleTime: 5000
  })
}

export function useTicket(ticketId) {
  return useQuery({
    queryKey: ['ticket', ticketId],
    queryFn: () => ticketService.getTicket(ticketId),
    enabled: !!ticketId,
    refetchInterval: 10000,
    staleTime: 3000
  })
}
