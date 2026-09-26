import { useQuery } from '@tanstack/react-query'
import { reviewService } from '../services/reviewService'

export function useReviews(status = 'pending', page = 1) {
  return useQuery({
    queryKey: ['reviews', status, page],
    queryFn: () => reviewService.getReviews(status, page),
    refetchInterval: 15000,
    staleTime: 5000
  })
}

export function useReview(reviewId) {
  return useQuery({
    queryKey: ['review', reviewId],
    queryFn: () => reviewService.getReview(reviewId),
    enabled: !!reviewId,
    refetchInterval: 5000,
    staleTime: 2000
  })
}
