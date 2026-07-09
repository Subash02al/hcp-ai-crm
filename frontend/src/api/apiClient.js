import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

// ── Chat / LangGraph Agent ──────────────────────────────────────────────────
export const sendChatMessage = (payload) =>
  api.post('/chat', payload).then(r => r.data)

// ── HCP Profiles ────────────────────────────────────────────────────────────
export const searchHcps = (query) =>
  api.get('/hcps', { params: { q: query } }).then(r => r.data)

export const getHcp = (hcpId) =>
  api.get(`/hcps/${hcpId}`).then(r => r.data)

// ── Interaction Logs ─────────────────────────────────────────────────────────
export const getInteractions = (hcpId) =>
  api.get('/interactions', { params: { hcp_id: hcpId } }).then(r => r.data)

export const createInteraction = (data) =>
  api.post('/interactions', data).then(r => r.data)

export const updateInteraction = (id, data) =>
  api.put(`/interactions/${id}`, data).then(r => r.data)

export default api
