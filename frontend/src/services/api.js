import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' }
})

api.interceptors.request.use((config) => {
  config.headers['X-Request-ID'] = crypto.randomUUID()
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status >= 500) {
      console.error('API Server Error:', error.response?.data || error.message)
    } else if (error.code === 'ECONNABORTED') {
      console.warn('API Request Timeout - Retrying...')
    }
    return Promise.reject(error)
  }
)

export default api
