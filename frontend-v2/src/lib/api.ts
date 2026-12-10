import axios from 'axios'
import type { SearchResponse, Source } from '../types/index'

const API_URL = (import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '' : 'http://localhost:8000')).replace(/\/+$/, '')

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Add request interceptor to include auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Add response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Clear token and redirect to login
      localStorage.removeItem('auth_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export async function searchKnowledge(query: string): Promise<SearchResponse> {
  const response = await api.post<SearchResponse>('/api/query/search', {
    query,
    limit: 20, // Increased from 5 to 20 for better context
  })
  return response.data
}

export async function searchResults(query: string, limit: number = 20, sourceFilter?: string[]): Promise<SearchResultsResponse> {
  const response = await api.post<SearchResultsResponse>('/api/query/search-results', {
    query,
    limit,
    source_filter: sourceFilter,
  })
  return response.data
}

export async function generateAIOverview(query: string, results: any[]): Promise<AIOverviewResponse> {
  const response = await api.post<AIOverviewResponse>('/api/query/ai-overview', {
    query,
    results,
  })
  return response.data
}

export async function getBrydges() {
  const response = await api.get('/api/brydges/')
  return response.data
}

export async function triggerSync(brydgeId: number) {
  const response = await api.post(`/api/brydges/${brydgeId}/sync`)
  return response.data
}

export async function disconnectBrydge(brydgeId: number) {
  const response = await api.delete(`/api/brydges/${brydgeId}`)
  return response.data
}

export async function getStats() {
  const response = await api.get('/api/query/stats')
  return response.data
}

export interface DigestItem {
  title: string
  description: string
  source: string
  timestamp: string
}

export interface DigestResponse {
  items: DigestItem[]
}

export interface ActionItem {
  title: string
  description: string
  priority: string
  source: string
  timestamp: string
  url?: string
}

export interface ActionResponse {
  items: ActionItem[]
}

export async function getDashboardDigest(): Promise<DigestResponse> {
  const response = await api.get<DigestResponse>('/api/query/dashboard/digest')
  return response.data
}

export async function getDashboardActions(): Promise<ActionResponse> {
  const response = await api.get<ActionResponse>('/api/query/dashboard/actions')
  return response.data
}

export async function clearDashboardCache(): Promise<void> {
  await api.post('/api/query/dashboard/clear-cache')
}

export async function refreshDashboardDigest(): Promise<DigestResponse> {
  await clearDashboardCache()
  return getDashboardDigest()
}

export async function refreshDashboardActions(): Promise<ActionResponse> {
  await clearDashboardCache()
  return getDashboardActions()
}

export interface SearchResultsResponse {
  results: Source[]
  query: string
  total_count: number
}

export interface AIOverviewResponse {
  overview: string
}

// Chat types
export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  sources?: Source[]
  error: boolean
  created_at: string
  chat_session_id: number
}

export interface ChatSession {
  id: number
  title: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  message_count: number
}

export interface ChatMessageRequest {
  content: string
  chat_session_id?: number
}

export interface ChatSessionCreate {
  title?: string
}

// User profile types
export interface UserProfile {
  id: number
  email: string
  full_name: string
  is_active: boolean
  created_at: string
}

export interface UserUpdateRequest {
  full_name?: string
  email?: string
}

export interface PasswordChangeRequest {
  current_password: string
  new_password: string
}

export interface PasswordVerifyRequest {
  password: string
}

// User profile API functions
export async function updateUserProfile(updates: UserUpdateRequest): Promise<UserProfile> {
  const response = await api.put<UserProfile>('/api/auth/me', updates)
  return response.data
}

export async function changePassword(passwordData: PasswordChangeRequest): Promise<UserProfile> {
  const response = await api.put<UserProfile>('/api/auth/change-password', passwordData)
  return response.data
}

export async function verifyPassword(password: string): Promise<{ verified: boolean }> {
  const response = await api.post<{ verified: boolean }>('/api/auth/verify-password', { password })
  return response.data
}

// Chat API functions

export async function getChatSessions(skip: number = 0, limit: number = 50): Promise<ChatSession[]> {
  const response = await api.get<ChatSession[]>(`/api/chat/sessions?skip=${skip}&limit=${limit}`)
  return response.data
}

export async function getChatSession(sessionId: number): Promise<ChatSession> {
  const response = await api.get<ChatSession>(`/api/chat/sessions/${sessionId}`)
  return response.data
}

export async function getChatMessages(sessionId: number, skip: number = 0, limit: number = 100): Promise<ChatMessage[]> {
  const response = await api.get<ChatMessage[]>(`/api/chat/sessions/${sessionId}/messages?skip=${skip}&limit=${limit}`)
  return response.data
}

export async function sendChatMessage(messageData: ChatMessageRequest): Promise<ChatMessage> {
  const response = await api.post<ChatMessage>('/api/chat/messages', messageData)
  return response.data
}

export async function sendChatMessageToSession(sessionId: number, messageData: ChatMessageRequest): Promise<ChatMessage> {
  const response = await api.post<ChatMessage>(`/api/chat/sessions/${sessionId}/messages`, messageData)
  return response.data
}

export async function updateChatSession(sessionId: number, title: string): Promise<ChatSession> {
  const response = await api.put<ChatSession>(`/api/chat/sessions/${sessionId}`, null, {
    params: { title }
  })
  return response.data
}

export async function deleteChatSession(sessionId: number): Promise<{ message: string }> {
  const response = await api.delete<{ message: string }>(`/api/chat/sessions/${sessionId}`)
  return response.data
}

export default api