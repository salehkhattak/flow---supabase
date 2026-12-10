import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  Activity,
  Bot,
  Loader2,
  MessageSquare,
  Plus,
  Send,
  Sparkles,
  Trash2,
} from 'lucide-react'
import AppShell from '../components/AppShell'
import { IntegrationBrandIcon } from '../components/BrandIcons'
import Message from '../components/Message'
import {
  deleteChatSession,
  getBrydges,
  getChatMessages,
  getChatSessions,
  sendChatMessage,
} from '../lib/api'
import type { Brydge, ChatMessage } from '../types/index'

export default function ChatPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [sessions, setSessions] = useState<any[]>([])
  const [currentSessionId, setCurrentSessionId] = useState<number | null>(null)
  const [brydges, setBrydges] = useState<Brydge[]>([])

  const loadSessionsAndBrydges = useCallback(async () => {
    const [sessionsRes, brydgesRes] = await Promise.allSettled([
      getChatSessions(),
      getBrydges(),
    ])
    if (sessionsRes.status === 'fulfilled' && Array.isArray(sessionsRes.value)) {
      setSessions(sessionsRes.value)
    }
    if (brydgesRes.status === 'fulfilled' && Array.isArray(brydgesRes.value)) {
      setBrydges(brydgesRes.value)
    }
  }, [])

  const loadSessionMessages = useCallback(async (sessionId: number) => {
    try {
      const data = await getChatMessages(sessionId)
      const mapped: ChatMessage[] = data.map((m) => ({
        id: m.id.toString(),
        role: m.role,
        content: m.content,
        sources: m.sources,
        timestamp: new Date(m.created_at),
      }))
      setMessages(mapped)
      setCurrentSessionId(sessionId)
    } catch (error) {
      console.error('Failed to load session messages:', error)
    }
  }, [])

  useEffect(() => {
    document.title = 'Agents & Chat — FLOW'
    loadSessionsAndBrydges()
    const chatParam = searchParams.get('chat')
    if (chatParam) {
      const parsed = Number(chatParam)
      if (!Number.isNaN(parsed)) {
        loadSessionMessages(parsed)
      }
    }
  }, [loadSessionsAndBrydges, loadSessionMessages, searchParams])

  const handleNewChat = () => {
    setCurrentSessionId(null)
    setMessages([])
    setSearchParams({})
  }

  const handleDeleteSession = async (sessionId: number, e: React.MouseEvent) => {
    e.stopPropagation()
    try {
      await deleteChatSession(sessionId)
      if (currentSessionId === sessionId) {
        handleNewChat()
      }
      await loadSessionsAndBrydges()
    } catch (error) {
      console.error('Failed to delete session:', error)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const promptText = input.trim()
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: promptText,
      timestamp: new Date(),
    }

    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    try {
      const response = await sendChatMessage({
        content: promptText,
        chat_session_id: currentSessionId || undefined,
      })

      if (response.chat_session_id && response.chat_session_id !== currentSessionId) {
        setCurrentSessionId(response.chat_session_id)
        setSearchParams({ chat: response.chat_session_id.toString() })
      }

      const assistantMessage: ChatMessage = {
        id: response.id.toString(),
        role: 'assistant',
        content: response.content,
        sources: response.sources,
        timestamp: new Date(response.created_at),
      }
      setMessages((prev) => [...prev, assistantMessage])
      await loadSessionsAndBrydges()
    } catch (error) {
      console.error('Failed to send message:', error)
      setMessages((prev) => [
        ...prev,
        {
          id: `${Date.now()}-err`,
          role: 'assistant',
          content: 'Unable to reach the FLOW orchestrator right now. Please verify the backend is running.',
          timestamp: new Date(),
        },
      ])
    } finally {
      setIsLoading(false)
    }
  }

  const activeBrydges = brydges.filter((b) => b.is_active)

  return (
    <AppShell
      title="Agents & Chat"
      subtitle="Orchestrate AI engineering workflows across your connected tools"
      actions={
        <button
          onClick={handleNewChat}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-foreground text-background hover:bg-foreground/90 text-xs font-medium transition-colors cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" />
          New Session
        </button>
      }
    >
      <div className="grid lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Agent Roster & Recent Sessions */}
        <div className="lg:col-span-4 space-y-5">
          {/* Active Agents Card */}
          <div className="rounded-2xl border border-foreground/10 bg-card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4" />
                <h2 className="text-sm font-semibold">Active Agents</h2>
              </div>
              <span className="font-mono text-[11px] text-emerald-700 flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse" />
                {isLoading ? 'Executing' : 'Ready'}
              </span>
            </div>

            <div className="space-y-2.5">
              {[
                {
                  name: 'Orchestrator Agent',
                  desc: 'Plans multi-tool queries & synthesizes answers',
                  progress: isLoading ? 65 : 100,
                },
                {
                  name: 'Slack & Jira Agent',
                  desc: 'Correlates threads, tickets & blockers',
                  progress: activeBrydges.length > 0 ? 100 : 25,
                },
              ].map((agent) => (
                <div
                  key={agent.name}
                  className="rounded-xl border border-foreground/10 bg-background/70 p-3.5 space-y-2"
                >
                  <div className="flex items-center justify-between text-xs font-medium">
                    <span>{agent.name}</span>
                    <span className="font-mono text-[10px] text-muted-foreground">
                      {agent.progress}%
                    </span>
                  </div>
                  <p className="text-[11px] text-muted-foreground">{agent.desc}</p>
                  <div className="h-1 rounded-full bg-secondary overflow-hidden">
                    <div
                      className="h-full bg-foreground rounded-full transition-all duration-300"
                      style={{ width: `${agent.progress}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-2 border-t border-foreground/10 flex items-center justify-between text-xs text-muted-foreground">
              <span className="font-mono text-[11px]">Connected sources</span>
              <div className="flex items-center gap-1.5">
                {activeBrydges.length > 0 ? (
                  activeBrydges.map((b) => (
                    <span
                      key={b.id}
                      title={b.brydge_type}
                      className="w-6 h-6 rounded-lg bg-secondary border border-foreground/10 flex items-center justify-center"
                    >
                      <IntegrationBrandIcon provider={b.brydge_type} className="w-3.5 h-3.5" />
                    </span>
                  ))
                ) : (
                  <span className="font-mono text-[11px]">None</span>
                )}
              </div>
            </div>
          </div>

          {/* Chat Sessions */}
          <div className="rounded-2xl border border-foreground/10 bg-card p-5 space-y-3">
            <div className="flex items-center gap-2">
              <MessageSquare className="w-4 h-4" />
              <h2 className="text-sm font-semibold">Recent Sessions</h2>
            </div>

            {sessions.length === 0 ? (
              <p className="text-xs text-muted-foreground py-3">
                Start a conversation to save your workflow history.
              </p>
            ) : (
              <div className="space-y-1.5 max-h-72 overflow-y-auto">
                {sessions.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => {
                      setSearchParams({ chat: s.id.toString() })
                      loadSessionMessages(s.id)
                    }}
                    className={`group flex items-center justify-between gap-2 px-3 py-2.5 rounded-xl text-xs cursor-pointer transition-colors ${
                      currentSessionId === s.id
                        ? 'bg-foreground text-background'
                        : 'hover:bg-secondary text-foreground'
                    }`}
                  >
                    <span className="truncate font-medium">
                      {s.title || `Session #${s.id}`}
                    </span>
                    <button
                      onClick={(e) => handleDeleteSession(s.id, e)}
                      className="opacity-0 group-hover:opacity-100 p-1 hover:text-red-500 transition-opacity"
                      aria-label="Delete session"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Conversation Workspace */}
        <div className="lg:col-span-8 rounded-2xl border border-foreground/10 bg-card flex flex-col min-h-[560px] max-h-[75vh]">
          <div className="px-6 py-4 border-b border-foreground/10 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4" />
              <span className="text-sm font-semibold">FLOW Orchestrator</span>
            </div>
            <span className="font-mono text-[11px] text-muted-foreground flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5" />
              {messages.length} messages
            </span>
          </div>

          <div className="flex-1 overflow-y-auto p-6 space-y-5">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center py-12 space-y-4">
                <div className="w-12 h-12 rounded-2xl bg-secondary border border-foreground/10 flex items-center justify-center">
                  <Bot className="w-6 h-6 text-foreground" />
                </div>
                <div className="max-w-md space-y-1.5">
                  <h3 className="font-display text-3xl tracking-tight">
                    Ask FLOW anything about your engineering work
                  </h3>
                  <p className="text-xs text-muted-foreground">
                    Query Slack threads, Jira sprint blockers, GitHub pull requests, and Confluence
                    docs in one place.
                  </p>
                </div>
                <div className="flex flex-wrap justify-center gap-2 pt-2">
                  {[
                    'Summarize recent Slack incident discussions',
                    'What Jira tickets are blocking this sprint?',
                    'Show recent pull requests needing review',
                  ].map((prompt) => (
                    <button
                      key={prompt}
                      onClick={() => setInput(prompt)}
                      className="text-xs px-3.5 py-2 rounded-full border border-foreground/15 bg-background hover:bg-secondary transition-colors cursor-pointer"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <Message key={msg.id} message={msg} darkMode={false} />
              ))
            )}

            {isLoading && (
              <div className="flex items-center gap-2.5 text-xs font-mono text-muted-foreground">
                <Loader2 className="w-4 h-4 animate-spin" />
                Coordinating agents across connected tools...
              </div>
            )}
          </div>

          <form
            onSubmit={handleSubmit}
            className="p-4 border-t border-foreground/10 flex items-center gap-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about Slack threads, Jira issues, or recent PRs..."
              className="flex-1 rounded-xl border border-foreground/15 bg-background px-4 py-3 text-sm focus:outline-none focus:border-foreground transition-colors"
            />
            <button
              type="submit"
              disabled={!input.trim() || isLoading}
              className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-foreground text-background hover:bg-foreground/90 disabled:opacity-50 text-xs font-medium transition-colors cursor-pointer"
            >
              Send
              <Send className="w-3.5 h-3.5" />
            </button>
          </form>
        </div>
      </div>
    </AppShell>
  )
}
