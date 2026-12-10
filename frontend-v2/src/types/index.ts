export interface ChatMessage {
    id: string | number
    role: 'user' | 'assistant'
    content: string
    sources?: Source[]
    timestamp: Date | string
    error?: boolean
  }
  
  export interface Source {
    source: string
    source_id: string
    title: string
    content: string
    url: string
    metadata?: Record<string, any>
  }
  
  export interface SearchResponse {
    answer: string
    sources: Source[]
    query: string
  }
  
  export interface Brydge {
    id: number
    brydge_type: string
    is_active: boolean
    last_sync_at: string | null
    sync_status: string
    sync_progress: number
    sync_error: string | null
    created_at: string
  }

  export interface ChatSession {
    id: number
    title: string | null
    is_active: boolean
    created_at: string
    updated_at: string
    message_count: number
  }