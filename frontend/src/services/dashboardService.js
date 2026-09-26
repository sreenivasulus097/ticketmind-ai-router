import api from './api'

export const dashboardService = {
  getOverview: async () => {
    const { data } = await api.get('/api/v1/dashboard/overview')
    return data
  },

  getRouting: async () => {
    const { data } = await api.get('/api/v1/dashboard/routing')
    return data
  },

  getAiPerformance: async () => {
    const { data } = await api.get('/api/v1/dashboard/ai-performance')
    return data
  },

  getAgentPerformance: async () => {
    const { data } = await api.get('/api/v1/dashboard/agent-performance')
    return data
  }
}
