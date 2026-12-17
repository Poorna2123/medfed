import axios from 'axios'

// Use relative URL so Vite proxy routes to backend — no hardcoded port needed
const BASE_URL = import.meta.env.VITE_API_URL || ''

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
})

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('medfed_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Handle 401 globally — but NOT on the login endpoint itself
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const isLoginEndpoint = err.config?.url?.includes('/api/auth/login')
    const isAlreadyOnLogin = window.location.pathname === '/login'

    if (err.response?.status === 401 && !isLoginEndpoint && !isAlreadyOnLogin) {
      localStorage.removeItem('medfed_token')
      localStorage.removeItem('medfed_user')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ─── Auth ────────────────────────────────────────────────────
export const authAPI = {
  login: (email, password) => {
    const form = new URLSearchParams()
    form.append('username', email)
    form.append('password', password)
    return api.post('/api/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      // Skip global 401 interceptor for login — handle error in AuthContext
      skipAuthRedirect: true,
    })
  },
  register: (data) => api.post('/api/auth/register', data),
  me: () => api.get('/api/auth/me'),
}

// ─── Dashboard ───────────────────────────────────────────────
export const dashboardAPI = {
  summary: () => api.get('/api/dashboard/summary'),
  metrics: () => api.get('/api/dashboard/metrics'),
}

// ─── Hospitals ───────────────────────────────────────────────
export const hospitalsAPI = {
  list: () => api.get('/api/hospitals'),
  get: (id) => api.get(`/api/hospitals/${id}`),
}

// ─── Training ────────────────────────────────────────────────
export const trainingAPI = {
  start: (config) => api.post('/api/training/start', config),
  stop: (sessionId) => api.post('/api/training/stop', { session_id: sessionId }),
  status: (sessionId) => api.get('/api/training/status', { params: sessionId ? { session_id: sessionId } : {} }),
  rounds: (sessionId) => api.get('/api/training/rounds', { params: sessionId ? { session_id: sessionId } : {} }),
  sessions: () => api.get('/api/training/sessions'),
}

// ─── Predictions ─────────────────────────────────────────────
export const predictionsAPI = {
  tabular: (data) => api.post('/api/predict/tabular', data),
  xray: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/predict/xray', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  datasets: () => api.get('/api/predict/datasets'),
}

// ─── Security ────────────────────────────────────────────────
export const securityAPI = {
  summary: () => api.get('/api/security/summary'),
  events: () => api.get('/api/security/events'),
  clients: () => api.get('/api/security/clients'),
}

// ─── Analytics ───────────────────────────────────────────────
export const analyticsAPI = {
  performance: (sessionId) => api.get('/api/analytics/performance', { params: sessionId ? { session_id: sessionId } : {} }),
  communication: () => api.get('/api/analytics/communication'),
  comparison: () => api.get('/api/analytics/comparison'),
}

// ─── Datasets ────────────────────────────────────────────────
export const datasetsAPI = {
  list: () => api.get('/api/datasets'),
  get: (id) => api.get(`/api/datasets/${id}`),
}

// ─── Experiments ─────────────────────────────────────────────
export const experimentsAPI = {
  list: () => api.get('/api/experiments'),
  get: (id) => api.get(`/api/experiments/${id}`),
  run: (data) => api.post('/api/experiments/run', data),
}

// ─── Audit ───────────────────────────────────────────────────
export const auditAPI = {
  logs: (params) => api.get('/api/audit/logs', { params }),
}

// ─── Admin ───────────────────────────────────────────────────
export const adminAPI = {
  users: () => api.get('/api/admin/users'),
  deleteUser: (id) => api.delete(`/api/admin/users/${id}`),
  overview: () => api.get('/api/admin/overview'),
}

export default api
