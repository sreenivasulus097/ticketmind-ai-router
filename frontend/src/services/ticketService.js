import api from './api'

export const ticketService = {
  getTickets: async (filters = {}) => {
    const params = new URLSearchParams()
    if (filters.page) params.append('page', filters.page)
    if (filters.per_page) params.append('per_page', filters.per_page)
    if (filters.status) params.append('status', filters.status)
    if (filters.topic) params.append('topic', filters.topic)
    if (filters.urgency) params.append('urgency', filters.urgency)

    const { data } = await api.get(`/api/v1/tickets?${params}`)
    return data
  },

  getTicket: async (ticketId) => {
    const { data } = await api.get(`/api/v1/tickets/${ticketId}`)
    return data
  },

  submitTicket: async (subject, description, requesterName, requesterEmail, channel) => {
    const { data } = await api.post('/api/v1/tickets', null, {
      params: { subject, description, requester_name: requesterName, requester_email: requesterEmail, channel }
    })
    return data
  },

  processTicket: async (ticketId) => {
    const { data } = await api.post(`/api/v1/tickets/${ticketId}/process`)
    return data
  },

  getDecision: async (ticketId) => {
    const { data } = await api.get(`/api/v1/tickets/${ticketId}/decision`)
    return data
  }
}
