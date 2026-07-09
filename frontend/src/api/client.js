import axios from 'axios'

// All requests go through the Vite proxy to the FastAPI backend (/api -> :8000).
const api = axios.create({ baseURL: '/api', headers: { 'Content-Type': 'application/json' } })

export const hcpApi = {
  list: () => api.get('/hcps').then((r) => r.data),
  followUps: (hcpId) => api.get(`/hcps/${hcpId}/follow-ups`).then((r) => r.data),
  updateFollowUp: (id, payload) =>
    api.patch(`/hcps/follow-ups/${id}`, payload).then((r) => r.data),
}

export const interactionApi = {
  list: (hcpId) => api.get('/interactions', { params: { hcp_id: hcpId } }).then((r) => r.data),
  create: (payload) => api.post('/interactions', payload).then((r) => r.data),
  update: (id, payload) => api.patch(`/interactions/${id}`, payload).then((r) => r.data),
}

export const chatApi = {
  send: (payload) => api.post('/chat', payload).then((r) => r.data),
}

export const assistantApi = {
  history: () => api.get('/assistant/history').then((r) => r.data),
  send: (message) => api.post('/assistant', { message }).then((r) => r.data),
  clear: () => api.delete('/assistant/history').then((r) => r.data),
}

export const metaApi = {
  health: () => api.get('/health').then((r) => r.data),
  tools: () => api.get('/agent/tools').then((r) => r.data),
}

export default api
