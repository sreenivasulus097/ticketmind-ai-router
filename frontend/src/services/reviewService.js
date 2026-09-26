import api from './api'

export const reviewService = {
  getReviews: async (status = 'pending', page = 1, perPage = 10) => {
    const { data } = await api.get('/api/v1/reviews', {
      params: { status, page, per_page: perPage }
    })
    return data
  },

  getReview: async (reviewId) => {
    const { data } = await api.get(`/api/v1/reviews/${reviewId}`)
    return data
  },

  approveReview: async (reviewId, reviewerId, notes) => {
    const { data } = await api.post(`/api/v1/reviews/${reviewId}/approve`, {
      reviewer_id: reviewerId,
      notes
    })
    return data
  },

  modifyReview: async (reviewId, reviewerId, team, urgency, topic, notes) => {
    const { data } = await api.post(`/api/v1/reviews/${reviewId}/modify`, {
      reviewer_id: reviewerId,
      team,
      urgency,
      topic,
      notes
    })
    return data
  },

  rejectReview: async (reviewId, reviewerId, notes) => {
    const { data } = await api.post(`/api/v1/reviews/${reviewId}/reject`, {
      reviewer_id: reviewerId,
      notes
    })
    return data
  }
}
