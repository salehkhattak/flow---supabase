import { useState, useEffect, useCallback } from 'react'
import { useNavigate, /* useLocation, */ useSearchParams } from 'react-router-dom'
import { Send, Loader2, Github, FileText, MessageSquare, Ticket, Sun, Moon, Clock, Plus, User, LogOut, Settings, Menu, X, Search, Home, Pencil } from 'lucide-react'
import { getBrydges, sendChatMessage, getChatSessions, getChatMessages, updateChatSession, deleteChatSession } from '../lib/api'
import Message from '../components/Message'
import type { ChatMessage } from '../types/index'
import githubIcon from '../assets/icons/github.png'
import jiraIcon from '../assets/icons/jira.png'
import confluenceIcon from '../assets/icons/confluence.png'
import slackIcon from '../assets/icons/slack.png'
import brydgeLogo from '../assets/icons/brydge_logo.png'
import { useAuth } from '../contexts/AuthContext'
import { useDarkMode } from '../contexts/DarkModeContext'

// Helper function to get display name from full name
const getDisplayName = (fullName: string | null | undefined): string => {
  if (!fullName || fullName.trim() === '') return 'User'
  return fullName.trim()
}

function ChatPage() {
  const navigate = useNavigate()
  // const location = useLocation() // TODO: Available for future use
  const [searchParams, setSearchParams] = useSearchParams()
  const { logout, user } = useAuth()
  const { darkMode, toggleDarkMode } = useDarkMode()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [animatingMessageId, setAnimatingMessageId] = useState<string | null>(null)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [placeholderText, setPlaceholderText] = useState('')
  const [isDeleting, setIsDeleting] = useState(false)
  const [loopIndex, setLoopIndex] = useState(0)
  const [showCursor, setShowCursor] = useState(true)
  const [activeBrydgesCount, setActiveBrydgesCount] = useState(0) // Default to 0, will be updated dynamically
  const [brydges, setBrydges] = useState<any[]>([]) // Store brydge data for icon status
  const [showRecentChatsDropdown, setShowRecentChatsDropdown] = useState(false)
  const [currentChatSessionId, setCurrentChatSessionId] = useState<number | null>(null)
  const [chatSessions, setChatSessions] = useState<any[]>([])
  const [editingSessionId, setEditingSessionId] = useState<number | null>(null)
  const [editingTitle, setEditingTitle] = useState('')
  const [deletingSessionId, setDeletingSessionId] = useState<number | null>(null)
  const [hoverTimeout, setHoverTimeout] = useState<number | null>(null)

  const brydgeIcons: Record<string, string> = {
    github: githubIcon,
    jira: jiraIcon,
    confluence: confluenceIcon,
    slack: slackIcon,
  }

  const handleSubmit = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date(),
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsLoading(true)

    try {
      // Use the new chat API with context
      const response = await sendChatMessage({
        content: input,
        chat_session_id: currentChatSessionId || undefined
      })
      
      // Update current session ID from response
      if (response.chat_session_id && response.chat_session_id !== currentChatSessionId) {
        setCurrentChatSessionId(response.chat_session_id)
        // Update URL to include the new chat session
        setSearchParams({ chat: response.chat_session_id.toString() })
        // Refresh chat sessions list to include the new session
        try {
          const sessions = await getChatSessions(0, 10)
          setChatSessions(sessions)
        } catch (error) {
          console.error('Error refreshing chat sessions:', error)
        }
      }
      
      const assistantMessage: ChatMessage = {
        id: response.id,
        role: response.role,
        content: response.content,
        sources: response.sources,
        timestamp: new Date(response.created_at),
        error: response.error,
      }

      setMessages(prev => [...prev, assistantMessage])
      setAnimatingMessageId(assistantMessage.id.toString())
    } catch (error) {
      console.error('Chat error:', error)
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error while processing your message. Please try again.',
        timestamp: new Date(),
        error: true,
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }, [input, isLoading, currentChatSessionId, setSearchParams])

  // Fetch Brydge count and chat sessions on component mount
  useEffect(() => {
    const fetchData = async () => {
      try {
        const brydgesData = await getBrydges()
        setBrydges(brydgesData)
        const activeCount = brydgesData.filter((brydge: any) => brydge.is_active).length
        setActiveBrydgesCount(activeCount)
        
        // Load recent chat sessions
        const sessions = await getChatSessions(0, 10)
        setChatSessions(sessions)
      } catch (error) {
        console.error('Error fetching data:', error)
      }
    }

    fetchData()
    document.title = 'Brydge Chat'
  }, [])

  // Load messages when chat session changes
  useEffect(() => {
    if (currentChatSessionId) {
      const loadMessages = async () => {
        try {
          const messages = await getChatMessages(currentChatSessionId)
          const formattedMessages: ChatMessage[] = messages.map(msg => ({
            id: msg.id,
            role: msg.role,
            content: msg.content,
            sources: msg.sources,
            timestamp: new Date(msg.created_at),
            error: msg.error
          }))
          setMessages(formattedMessages)
        } catch (error) {
          console.error('Error loading messages:', error)
        }
      }
      loadMessages()
    }
  }, [currentChatSessionId])

  const handleNewChat = useCallback(() => {
    // Just clear the current session and messages - new session will be created when first message is sent
    setCurrentChatSessionId(null)
    setMessages([])
    // Navigate to clean /chat URL
    navigate('/chat')
  }, [navigate])

  const loadChatSafely = useCallback(async (sessionId: number) => {
    try {
      // Try to load messages for this chat session
      const apiMessages = await getChatMessages(sessionId)
      // Convert API response to component format
      const messages: ChatMessage[] = apiMessages.map(msg => ({
        id: msg.id,
        role: msg.role,
        content: msg.content,
        sources: msg.sources,
        timestamp: new Date(msg.created_at),
        error: msg.error,
        chat_session_id: msg.chat_session_id
      }))
      setCurrentChatSessionId(sessionId)
      setMessages(messages)
      // Update URL to include chat parameter
      setSearchParams({ chat: sessionId.toString() })
    } catch (error: any) {
      // If unauthorized (404) or any other error, redirect to new chat
      console.warn('Failed to load chat session:', error)
      setCurrentChatSessionId(null)
      setMessages([])
      setSearchParams({})
    }
  }, [setSearchParams])

  const handleLoadChat = useCallback(async (sessionId: number) => {
    setCurrentChatSessionId(sessionId)
    // Update URL to include chat parameter
    setSearchParams({ chat: sessionId.toString() })
  }, [setSearchParams])

  const handleRenameSession = useCallback(async (sessionId: number, newTitle: string) => {
    try {
      await updateChatSession(sessionId, newTitle)
      // Refresh chat sessions list
      const sessions = await getChatSessions()
      setChatSessions(sessions)
      setEditingSessionId(null)
      setEditingTitle('')
    } catch (error) {
      console.error('Error renaming session:', error)
    }
  }, [])

  const handleDeleteSession = useCallback(async (sessionId: number) => {
    try {
      await deleteChatSession(sessionId)
      // Refresh chat sessions list
      const sessions = await getChatSessions()
      setChatSessions(sessions)
      // If we deleted the current session, clear it and URL
      if (currentChatSessionId === sessionId) {
        setCurrentChatSessionId(null)
        setMessages([])
        setSearchParams({})
      }
      setDeletingSessionId(null)
    } catch (error) {
      console.error('Error deleting session:', error)
    }
  }, [currentChatSessionId, setSearchParams])

  const startEditing = useCallback((sessionId: number, currentTitle: string) => {
    setEditingSessionId(sessionId)
    setEditingTitle(currentTitle)
  }, [])

  const cancelEditing = useCallback(() => {
    setEditingSessionId(null)
    setEditingTitle('')
  }, [])

  // Handle query parameters for chat and prefilled messages
  useEffect(() => {
    const query = searchParams.get('q')
    const chatId = searchParams.get('chat')
    
    
    // Handle prefilled message from dashboard/search (existing functionality)
    if (query) {
      setInput(query)
      // Auto-submit the query after a short delay
      setTimeout(() => {
        handleSubmit({ preventDefault: () => {} } as React.FormEvent)
        // Clear only the query parameter, keep chat parameter if present
        const newParams = new URLSearchParams(searchParams)
        newParams.delete('q')
        setSearchParams(newParams)
      }, 1000)
    }
    
    // Handle chat ID parameter for loading specific chat
    if (chatId && !query) {
      const sessionId = parseInt(chatId, 10)
      if (!isNaN(sessionId)) {
        loadChatSafely(sessionId)
      }
    }
  }, [searchParams, setSearchParams, loadChatSafely])

  // Cleanup hover timeout on unmount
  useEffect(() => {
    return () => {
      if (hoverTimeout) {
        clearTimeout(hoverTimeout)
      }
    }
  }, [hoverTimeout])

  const suggestions = [
    { text: "What is this file about?", icon: FileText },
    { text: "Show me recent pull requests", icon: Github },
    { text: "Find open issues", icon: Ticket },
    { text: "What projects am I working on?", icon: MessageSquare }
  ]

  // Format chat sessions for display
  const formatChatTime = (timestamp: string) => {
    if (!timestamp) return 'Unknown'
    // Ensure the date string is treated as UTC if it doesn't have timezone info
    const dateStr = timestamp.includes('T') && !timestamp.includes('Z') && !timestamp.includes('+') ? timestamp + 'Z' : timestamp
    const chatDate = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - chatDate.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMins / 60)
    const diffDays = Math.floor(diffHours / 24)

    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    if (diffDays < 7) return `${diffDays}d ago`
    return chatDate.toLocaleDateString()
  }

  const typingTexts = [
    "engineering knowledge...",
    "Github repos...",
    "Jira tickets...",
    "Confluence docs...",
    "Slack messages..."
  ]

  useEffect(() => {
    const staticPart = "Ask me anything about your "
    const currentText = typingTexts[loopIndex]
    const typingSpeed = 100
    const deletingSpeed = 50
    const pauseBeforeDelete = 2000
    const pauseBeforeType = 500

    let timeout: ReturnType<typeof setTimeout>

    if (!isDeleting) {
      if (placeholderText.length < staticPart.length + currentText.length) {
        timeout = setTimeout(() => {
          setPlaceholderText(staticPart + currentText.slice(0, placeholderText.length - staticPart.length + 1))
        }, typingSpeed)
      } else {
        timeout = setTimeout(() => {
          setIsDeleting(true)
        }, pauseBeforeDelete)
      }
    } else {
      if (placeholderText.length > staticPart.length) {
        timeout = setTimeout(() => {
          setPlaceholderText(placeholderText.slice(0, -1))
        }, deletingSpeed)
      } else {
        setIsDeleting(false)
        setLoopIndex((prev) => (prev + 1) % typingTexts.length)
        timeout = setTimeout(() => {}, pauseBeforeType)
      }
    }

    return () => clearTimeout(timeout)
  }, [placeholderText, isDeleting, loopIndex])

  useEffect(() => {
    const cursorInterval = setInterval(() => {
      setShowCursor(prev => !prev)
    }, 500)

    return () => clearInterval(cursorInterval)
  }, [])

  const handleAnimationComplete = () => {
    setAnimatingMessageId(null)
  }

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <div className={`flex h-screen ${darkMode ? 'bg-slate-950' : 'bg-slate-50'}`}>
      {/* Sidebar */}
      <aside 
        className={`${sidebarOpen ? 'w-80' : 'w-16'} transition-all duration-300 ${
          darkMode ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'
        } border-r flex flex-col`}
      >
        <div 
          style={{ 
            paddingTop: sidebarOpen ? '1.25rem' : '1.25rem',
            paddingBottom: sidebarOpen ? '1.25rem' : '0.125rem',
            paddingLeft: sidebarOpen ? '1.5rem' : '0.5rem',
            paddingRight: sidebarOpen ? '1.5rem' : '0.5rem',
            display: 'flex', 
            alignItems: 'center', 
            justifyContent: sidebarOpen ? 'flex-start' : 'center' 
          }}
          className={`${sidebarOpen ? `${darkMode ? 'border-slate-800' : 'border-slate-200'} border-b` : ''}`}
        >
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            style={{ padding: sidebarOpen ? '0.75rem' : '0.9rem' }}
            className={`group ${sidebarOpen ? 'rounded-xl' : 'rounded-xl'} transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
          >
            {sidebarOpen ? (
              <X size={20} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-600 group-hover:text-violet-500'}`} />
            ) : (
              <Menu size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-600 group-hover:text-violet-500'}`} />
            )}
          </button>
        </div>

        {sidebarOpen ? (
          <>
            <div style={{ padding: '1.5rem', paddingBottom: 0 }}>
              <button 
                onClick={() => navigate('/dashboard')}
                style={{ padding: '0.875rem 1.25rem', marginBottom: '1rem' }}
                className={`w-full flex items-center justify-center gap-3 rounded-xl font-medium transition-all ${
                  darkMode 
                    ? 'bg-white/10 hover:bg-white/20 text-slate-300 hover:text-violet-400' 
                    : 'bg-black/10 hover:bg-black/20 text-slate-600 hover:text-violet-600'
                }`}
              >
                <Home className="w-5 h-5" />
                Dashboard
              </button>
              <div className="grid grid-cols-2 gap-3">
              <button 
                onClick={handleNewChat}
                style={{ padding: '0.875rem 1rem' }}
                className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
              >
                <Plus className="w-4 h-4" />
                New Chat
              </button>
                <button 
                  onClick={() => navigate('/search')}
                  style={{ padding: '0.875rem 1rem' }}
                  className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
                >
                  <Search className="w-4 h-4" />
                  Search
                </button>
              </div>
            </div>
            
            <div style={{ padding: '1.5rem' }} className="flex-1 overflow-y-auto">
          <div style={{ marginBottom: '1.5rem', paddingLeft: '0.25rem' }} className="flex items-center gap-3">
            <Clock className={`w-4 h-4 ${darkMode ? 'text-slate-500' : 'text-slate-400'}`} />
            <h3 className={`text-xs font-semibold uppercase tracking-wider ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
              Recent Chats
            </h3>
          </div>
          
          <div className="space-y-3">
            {chatSessions.map((session) => (
              <div
                key={session.id}
                className={`relative group rounded-xl transition-all ${
                  currentChatSessionId === session.id
                    ? darkMode 
                      ? 'bg-slate-800 border-slate-700' 
                      : 'bg-slate-100 border-slate-200'
                    : darkMode 
                      ? 'hover:bg-slate-800 border border-transparent hover:border-slate-700' 
                      : 'hover:bg-slate-100 border border-transparent hover:border-slate-200'
                }`}
              >
                <button
                  onClick={() => handleLoadChat(session.id)}
                  style={{ padding: '1rem', paddingRight: '3.5rem' }}
                  className="w-full text-left"
                >
                  {editingSessionId === session.id ? (
                    <div className="space-y-2">
                      <input
                        type="text"
                        value={editingTitle}
                        onChange={(e) => {
                          const value = e.target.value
                          if (value.length <= 45) {
                            setEditingTitle(value)
                          }
                        }}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') {
                            handleRenameSession(session.id, editingTitle)
                          } else if (e.key === 'Escape') {
                            cancelEditing()
                          }
                        }}
                        onBlur={() => handleRenameSession(session.id, editingTitle)}
                        className={`w-full px-2 py-1 text-sm rounded border ${
                          darkMode 
                            ? 'bg-slate-700 border-slate-600 text-white' 
                            : 'bg-white border-slate-300 text-slate-900'
                        }`}
                        maxLength={45}
                        autoFocus
                      />
                      <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                        {editingTitle.length}/45 characters
                      </div>
                    </div>
                  ) : (
                    <>
                      <div style={{ marginBottom: '0.375rem' }} className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                        {session.title || `Chat ${session.id}`}
                      </div>
                      <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                        {formatChatTime(session.updated_at)} • {session.message_count} messages
                      </div>
                    </>
                  )}
                </button>
                
                {editingSessionId !== session.id && (
                  <div className="absolute top-3 right-3 opacity-0 group-hover:opacity-100 transition-opacity">
                    <div className="flex gap-2">
                      <button
                        onClick={(e) => {
                          e.stopPropagation()
                          startEditing(session.id, session.title || `Chat ${session.id}`)
                        }}
                        className={`p-1 rounded hover:bg-slate-600 transition-colors ${
                          darkMode ? 'text-slate-400 hover:text-white' : 'text-slate-500 hover:text-slate-700'
                        }`}
                        title="Rename chat"
                      >
                        <Pencil size={12} />
                      </button>
                      <button
                        onClick={(e) => {
                          e.stopPropagation()
                          setDeletingSessionId(session.id)
                        }}
                        className={`p-1 rounded hover:bg-red-600 transition-colors ${
                          darkMode ? 'text-slate-400 hover:text-white' : 'text-slate-500 hover:text-white'
                        }`}
                        title="Delete chat"
                      >
                        <X size={12} />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
          </>
        ) : (
          <>
            <div className="flex flex-col items-center" style={{ paddingTop: '0.125rem', paddingBottom: '0.75rem', gap: '0.125rem' }}>
              <button 
                onClick={() => navigate('/dashboard')}
                style={{ padding: '0.9rem' }}
                className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
              >
                <Home size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
              </button>
              <button 
                onClick={handleNewChat}
                style={{ padding: '0.9rem' }}
                className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
              >
                <Plus size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
              </button>
              <button 
                onClick={() => navigate('/search')}
                style={{ padding: '0.9rem' }}
                className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
              >
                <Search size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
              </button>
              
              <div
                className="relative"
                onMouseEnter={() => {
                  if (hoverTimeout) {
                    clearTimeout(hoverTimeout)
                    setHoverTimeout(null)
                  }
                  setShowRecentChatsDropdown(true)
                }}
                onMouseLeave={() => {
                  const timeout = setTimeout(() => {
                    setShowRecentChatsDropdown(false)
                  }, 150) // 150ms delay before hiding
                  setHoverTimeout(timeout)
                }}
              >
                <button
                  onClick={() => setSidebarOpen(true)}
                  style={{ padding: '0.9rem' }}
                  className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
                >
                  <Clock size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
                </button>
                
                {showRecentChatsDropdown && (
                  <div 
                    className={`absolute left-full top-0 w-64 rounded-xl shadow-xl z-50 ${
                      darkMode ? 'bg-slate-900/90' : 'bg-white/90'
                    } backdrop-blur-md`}
                    style={{ padding: '1rem', marginLeft: '2px' }}
                  >
                    <div className="space-y-3">
                      {chatSessions.slice(0, 5).map((session) => (
                        <button
                          key={session.id}
                          onClick={() => handleLoadChat(session.id)}
                          style={{ padding: '1rem' }}
                          className={`w-full text-left rounded-xl transition-all group ${
                            currentChatSessionId === session.id
                              ? darkMode 
                                ? 'bg-slate-800' 
                                : 'bg-slate-100'
                              : darkMode 
                                ? 'hover:bg-slate-800' 
                                : 'hover:bg-slate-100'
                          }`}
                        >
                          <div style={{ marginBottom: '0.375rem' }} className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                            {session.title || `Chat ${session.id}`}
                          </div>
                          <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                            {formatChatTime(session.updated_at)} • {session.message_count} messages
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
            
            <div className="flex-1"></div>
          </>
        )}

        <div 
          style={{ padding: sidebarOpen ? '1.5rem' : '0.75rem' }}
          className={`${darkMode ? 'border-slate-800' : 'border-slate-200'} border-t`}
        >
          {sidebarOpen ? (
            <div 
              style={{ padding: '1.25rem' }}
              className={`rounded-xl ${darkMode ? 'bg-slate-800' : 'bg-slate-100'}`}
            >
              <div style={{ marginBottom: '1rem' }} className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className={`w-2 h-2 rounded-full ${activeBrydgesCount > 0 ? (darkMode ? 'bg-emerald-400' : 'bg-emerald-500') : (darkMode ? 'bg-red-400' : 'bg-red-500')} ${activeBrydgesCount > 0 ? 'animate-pulse' : ''}`}></div>
                  <span className={`text-xs font-medium ${activeBrydgesCount > 0 ? (darkMode ? 'text-emerald-400' : 'text-emerald-600') : (darkMode ? 'text-red-400' : 'text-red-600')}`}>
                    {activeBrydgesCount} {activeBrydgesCount === 1 ? 'Brydge' : 'Brydges'} Active
                  </span>
                </div>
                <button
                  onClick={() => navigate('/brydges')}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    darkMode 
                      ? 'text-slate-400 hover:text-violet-400' 
                      : 'text-slate-600 hover:text-violet-500'
                  }`}
                >
                  <Settings className="w-3 h-3" />
                  Manage
                </button>
              </div>
              <div className="flex gap-3">
                {['github', 'jira', 'confluence', 'slack'].map(type => {
                  const iconSrc = brydgeIcons[type]
                  const isActive = brydges.some(b => b.brydge_type === type && b.is_active)
                  return (
                    <div 
                      key={type}
                      className={`w-11 h-11 rounded-lg flex items-center justify-center ${
                        isActive
                          ? darkMode ? 'bg-slate-700' : 'bg-white'
                          : darkMode ? 'bg-slate-800/50' : 'bg-slate-200/50'
                      }`}
                    >
                      <img 
                        src={iconSrc} 
                        alt={type}
                        className={`w-5 h-5 ${isActive ? '' : 'opacity-30'} ${
                          type === 'github' && darkMode ? 'invert' : ''
                        }`}
                      />
                    </div>
                  )
                })}
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center gap-2">
              <div className={`w-2 h-2 rounded-full ${activeBrydgesCount > 0 ? (darkMode ? 'bg-emerald-400' : 'bg-emerald-500') : (darkMode ? 'bg-red-400' : 'bg-red-500')} ${activeBrydgesCount > 0 ? 'animate-pulse' : ''}`}></div>
              <span className={`text-xs font-medium ${activeBrydgesCount > 0 ? (darkMode ? 'text-emerald-400' : 'text-emerald-600') : (darkMode ? 'text-red-400' : 'text-red-600')}`}>
                {activeBrydgesCount}
              </span>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden relative">
        {/* Header */}
        <header 
          className={`absolute top-0 left-0 right-0 z-10 flex items-center justify-between backdrop-blur-md ${
            darkMode ? 'bg-slate-950/80' : 'bg-slate-50/80'
          }`}
        >
          <button 
            onClick={() => navigate('/')}
            style={{ 
              padding: '1.25rem 2rem',
              paddingBottom: '2rem',
              maskImage: 'linear-gradient(to bottom, black 50%, transparent 100%)',
              WebkitMaskImage: 'linear-gradient(to bottom, black 50%, transparent 100%)'
            }}
            className="flex items-center gap-4 group cursor-pointer text-left"
          >
            <div className="w-11 h-11 flex items-center justify-center">
              <img 
                src={brydgeLogo}
                alt="Brydge Logo"
                className="w-10 h-10 transition-transform group-hover:scale-110"
              />
            </div>
            <div>
              <h1 className={`text-xl font-bold transition-colors ${darkMode ? 'text-white group-hover:text-violet-400' : 'text-slate-900 group-hover:text-violet-600'}`}>Brydge Chat</h1>
              <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>AI Knowledge Hub</p>
            </div>
          </button>
          
          <div className="flex items-center gap-3 relative z-20" style={{ padding: '1.25rem 2rem', paddingBottom: '2rem' }}>
            <button
              onClick={toggleDarkMode}
              style={{ padding: '0.75rem' }}
              className={`rounded-xl transition-all border ${
                darkMode 
                  ? 'border-slate-700 hover:bg-slate-800 hover:border-yellow-400' 
                  : 'border-slate-200 hover:bg-slate-100 hover:border-slate-600'
              }`}
            >
              {darkMode ? (
                <Sun className="w-5 h-5 text-yellow-400" />
              ) : (
                <Moon className="w-5 h-5 text-slate-600" />
              )}
            </button>
            
            <div 
              className="relative z-30"
              onMouseEnter={() => setShowUserMenu(true)}
              onMouseLeave={() => setShowUserMenu(false)}
            >
              <button 
                style={{ padding: '0.75rem' }}
                className={`group rounded-xl transition-all border relative z-10 ${
                  darkMode 
                    ? showUserMenu ? 'border-transparent' : 'border-slate-700'
                    : showUserMenu ? 'border-transparent' : 'border-slate-200'
                }`}
              >
                <User className={`w-5 h-5 transition-colors ${
                  showUserMenu 
                    ? darkMode ? 'text-violet-400' : 'text-violet-500'
                    : darkMode ? 'text-slate-300' : 'text-slate-600'
                }`} />
              </button>
              
              {showUserMenu && (
                <div 
                  style={{ paddingTop: '3.5rem', paddingLeft: '0.5rem', paddingRight: '0.5rem', paddingBottom: '0.5rem', width: 'max-content', minWidth: '180px' }}
                  className={`absolute right-0 top-0 rounded-xl shadow-xl ${
                    darkMode 
                      ? 'bg-slate-900/90' 
                      : 'bg-slate-100/90'
                  }`}
                >
                  {/* Invisible placeholder to set container width based on username */}
                  <div style={{ visibility: 'hidden', height: 0, overflow: 'hidden', padding: '0 2rem' }}>
                    <span className="text-sm font-medium whitespace-nowrap">
                      Hi, {getDisplayName(user?.full_name)}
                    </span>
                  </div>
                  
                  <div 
                    style={{ position: 'absolute', top: 0, left: '0.5rem', right: '3.25rem', paddingTop: '0.75rem', paddingBottom: '0.75rem' }}
                    className="flex items-center justify-end pr-3"
                  >
                    <span className={`text-sm font-medium whitespace-nowrap ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                      Hi, {getDisplayName(user?.full_name)}
                    </span>
                  </div>
                  <button 
                    onClick={() => navigate('/settings')}
                    style={{ padding: '0.75rem 1rem' }}
                    className={`group w-full flex items-center gap-3 rounded-lg text-sm font-medium transition-colors ${
                      darkMode 
                        ? 'hover:bg-slate-700 text-slate-300 hover:text-violet-400' 
                        : 'hover:bg-slate-100 text-slate-700 hover:text-violet-500'
                    }`}
                  >
                    <Settings className={`w-4 h-4 transition-colors ${darkMode ? 'group-hover:text-violet-400' : 'group-hover:text-violet-500'}`} />
                    Settings
                  </button>
                  
                  <button 
                    onClick={handleLogout}
                    style={{ padding: '0.75rem 1rem' }}
                    className={`group w-full flex items-center gap-3 rounded-lg text-sm font-medium transition-colors ${
                      darkMode 
                        ? 'hover:bg-slate-700 text-slate-300 hover:text-violet-400' 
                        : 'hover:bg-slate-100 text-slate-700 hover:text-violet-500'
                    }`}
                  >
                    <LogOut className={`w-4 h-4 transition-colors ${darkMode ? 'group-hover:text-violet-400' : 'group-hover:text-violet-500'}`} />
                    Logout
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Chat Area */}
        <div className={`flex-1 overflow-y-auto flex justify-center ${messages.length === 0 ? 'items-center' : 'items-start'}`} style={{ paddingTop: '5rem', paddingBottom: '10rem' }}>
          <div className="max-w-4xl px-8 w-full">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center text-center py-12">
                <div className="mb-12">
                  <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center shadow-2xl mx-auto">
                    <MessageSquare className="w-12 h-12 text-white" />
                  </div>
                </div>

                <h2 className={`text-5xl md:text-6xl font-bold mb-6 leading-tight bg-clip-text text-transparent ${
                  darkMode 
                    ? 'bg-gradient-to-r from-slate-200 via-slate-100 to-slate-500'
                    : 'bg-gradient-to-r from-violet-600 via-violet-400 to-purple-600'
                }`}>
                  Ask me anything.
                </h2>
                
                <p style={{ paddingTop: '0.5rem', paddingBottom: '1.5rem' }} className={`text-lg mb-16 max-w-2xl leading-relaxed ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                  Ask questions across your GitHub repos, Jira tickets, Confluence docs, and Slack messages—all in one place
                </p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 w-full max-w-3xl">
                  {suggestions.map((suggestion, i) => {
                    const Icon = suggestion.icon
                    return (
                      <button
                        key={i}
                        onClick={() => setInput(suggestion.text)}
                        style={{ padding: '1.25rem' }}
                        className={`group border rounded-2xl text-left transition-all ${
                          darkMode
                            ? 'border-slate-700 hover:bg-slate-800/60 hover:border-transparent'
                            : 'border-slate-200 hover:bg-slate-100 hover:border-transparent'
                        }`}
                      >
                        <div className="flex items-center gap-4">
                          <div className={`w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0 ${
                            darkMode ? 'bg-slate-800' : 'bg-slate-100'
                          }`}>
                            <Icon className={`w-5 h-5 transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
                          </div>
                          <span className={`text-base font-medium leading-relaxed transition-colors ${darkMode ? 'text-slate-200 group-hover:text-violet-400' : 'text-slate-700 group-hover:text-violet-500'}`}>
                            {suggestion.text}
                          </span>
                        </div>
                      </button>
                    )
                  })}
                </div>
              </div>
            ) : (
              <div className="space-y-16 py-8">
                {messages.map((message) => (
                  <Message 
                    key={message.id} 
                    message={message} 
                    darkMode={darkMode}
                    shouldAnimate={message.id === animatingMessageId}
                    onAnimationComplete={message.id === animatingMessageId ? handleAnimationComplete : undefined}
                  />
                ))}
                {isLoading && (
                  <div className={`flex items-center gap-3 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>Searching knowledge base...</span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Input Area */}
        <div 
          style={{ 
            paddingLeft: '2rem', 
            paddingRight: '2rem', 
            paddingBottom: '1.5rem',
            paddingTop: '5rem',
            maskImage: 'linear-gradient(to bottom, transparent 0%, black 50%)',
            WebkitMaskImage: 'linear-gradient(to bottom, transparent 0%, black 50%)'
          }}
          className={`absolute bottom-0 left-0 right-0 flex justify-center backdrop-blur-md ${darkMode ? 'bg-slate-950/70' : 'bg-slate-50/70'}`}
        >
          <div className="max-w-4xl w-full">
            <form onSubmit={handleSubmit} style={{ marginBottom: '1rem' }} className="relative">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={placeholderText + (showCursor ? '|' : '')}
                disabled={isLoading}
                style={{ paddingLeft: '1.25rem', paddingRight: '4.5rem', paddingTop: '1rem', paddingBottom: '1rem' }}
                className={`w-full text-base border rounded-2xl focus:outline-none focus:ring-2 focus:border-transparent transition-all shadow-sm disabled:opacity-50 disabled:cursor-not-allowed ${
                  darkMode
                    ? 'bg-slate-800/30 border-slate-700/50 text-white placeholder-slate-500 focus:ring-violet-500 focus:bg-slate-800 focus:border-slate-700'
                    : 'bg-white/30 border-slate-200/50 text-slate-900 placeholder-slate-400 focus:ring-violet-400 focus:bg-white focus:border-slate-200'
                }`}
              />
              <button 
                type="submit"
                disabled={isLoading || !input.trim()}
                style={{ padding: '0.875rem' }}
                className="absolute right-3 top-1/2 -translate-y-1/2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send className="w-5 h-5 text-white" />
              </button>
            </form>
            
            <div className="flex items-center justify-between px-1">
              <p className={`text-sm ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                Press <kbd className={`px-3 py-2 rounded-md border text-xs font-mono ${
                  darkMode 
                    ? 'bg-slate-800 border-slate-700 text-slate-400' 
                    : 'bg-slate-100 border-slate-300 text-slate-600'
                }`}>Enter</kbd> to send
              </p>
              <p className={`text-sm ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                Brydge can make mistakes. Check responses for accuracy.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Delete Confirmation Dialog */}
      {deletingSessionId && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className={`p-6 rounded-xl max-w-md w-full mx-4 ${
            darkMode ? 'bg-slate-800 border border-slate-700' : 'bg-white border border-slate-200'
          }`}>
            <h3 className={`text-lg font-semibold mb-4 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
              Delete Chat
            </h3>
            <p className={`mb-6 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
              Are you sure you want to delete this chat? This action cannot be undone.
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setDeletingSessionId(null)}
                className={`px-4 py-2 rounded-lg transition-colors ${
                  darkMode 
                    ? 'bg-slate-700 hover:bg-slate-600 text-white' 
                    : 'bg-slate-200 hover:bg-slate-300 text-slate-700'
                }`}
              >
                Cancel
              </button>
              <button
                onClick={() => handleDeleteSession(deletingSessionId)}
                className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg transition-colors"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default ChatPage
