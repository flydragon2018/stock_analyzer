import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  },
)

export default api

// Auth APIs
export const authAPI = {
  register: (data: { username: string; email: string; password: string }) =>
    api.post('/auth/register', data),
  login: (data: { username: string; password: string }) =>
    api.post('/auth/login', data),
  getMe: () => api.get('/auth/me'),
}

// Stock Analysis APIs
export const stockAPI = {
  freeAnalyze: (data: { stock_code: string; stock_name: string; market?: string; model?: string }) =>
    api.post('/stock/analyze/free', data),
  paidAnalyze: (data: { stock_code: string; stock_name: string; market?: string; model?: string }) =>
    api.post('/stock/analyze/paid', data),
  getHistory: () => api.get('/stock/history'),
}

// Payment APIs
export const paymentAPI = {
  getPlans: () => api.get('/payment/plans'),
  subscribe: (data: {
    plan_type: string
    payment_method?: string
    card_number?: string
    card_holder?: string
    expiry_date?: string
    cvv?: string
  }) => api.post('/payment/subscribe', data),
  createOrder: (data: { plan_type: string; payment_method?: string }) =>
    api.post('/payment/create-order', data),
  getOrderStatus: (orderId: string) =>
    api.get(`/payment/order/${orderId}/status`),
  getHistory: () => api.get('/payment/history'),
}
