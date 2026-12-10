import { useState } from 'react'
import { Send, Loader2, Sparkles, Github, FileText, MessageSquare, Ticket } from 'lucide-react'
import { searchKnowledge } from '../lib/api'
import Message from './Message'
import type { ChatMessage } from '../types/index'

interface ChatInterfaceProps {
  darkMode: boolean
}

export default function ChatInterface({ darkMode }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const suggestions = [
    { text: "What is MineLand?", icon: FileText },
    { text: "Show me recent pull requests", icon: Github },
    { text: "Find open issues", icon: Ticket },
    { text: "What projects am I working on?", icon: MessageSquare }
  ]

  const textSecondary = darkMode ? 'text-slate-400' : 'text-slate-600'
  const textTertiary = darkMode ? 'text-slate-500' : 'text-slate-400'

  const handleSubmit = async (e: React.FormEvent) => {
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
      const response = await searchKnowledge(input)
      
      const assistantMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        timestamp: new Date(),
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error. Please try again.',
        timestamp: new Date(),
        error: true,
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-full overflow-hidden">
      {/* Messages Container */}
      <div className="flex-1 overflow-y-auto px-4 py-8">
        <div className="max-w-5xl mx-auto">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center px-4 min-h-[60vh]">
              {/* Hero Section */}
              <div className="mb-8 relative">
                <div className={`absolute inset-0 blur-3xl rounded-full ${darkMode ? 'bg-violet-500/20' : 'bg-violet-400/20'}`}></div>
                <div className={`relative w-24 h-24 rounded-2xl ${darkMode ? 'bg-gradient-to-br from-violet-500 to-purple-600' : 'bg-gradient-to-br from-violet-400 to-purple-500'} flex items-center justify-center shadow-2xl ${darkMode ? 'shadow-violet-500/30' : 'shadow-violet-400/30'}`}>
                  <Sparkles className="w-12 h-12 text-white" />
                </div>
              </div>

              <h2 className={`text-4xl md:text-5xl font-bold mb-4 ${darkMode ? 'bg-gradient-to-r from-white to-slate-400' : 'bg-gradient-to-r from-slate-900 to-slate-600'} bg-clip-text text-transparent`}>
                Ask me anything about<br />your codebase
              </h2>
              
              <p className={`text-lg mb-12 max-w-2xl ${textSecondary}`}>
                Search across your GitHub repos, Jira tickets, Confluence docs, and Slack messages—all in one place
              </p>

              {/* Suggestion Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-2xl">
                {suggestions.map((suggestion, i) => {
                  const Icon = suggestion.icon
                  return (
                    <button
                      key={i}
                      onClick={() => setInput(suggestion.text)}
                      className={`group relative overflow-hidden p-4 border rounded-xl text-left transition-all duration-200 backdrop-blur-sm ${
                        darkMode
                          ? 'bg-slate-800/40 hover:bg-slate-800/60 border-slate-700/50 hover:border-violet-500/50'
                          : 'bg-white/60 hover:bg-white/80 border-slate-200 hover:border-violet-400/50 shadow-sm'
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-colors ${
                          darkMode
                            ? 'bg-slate-700/50 group-hover:bg-violet-500/20'
                            : 'bg-slate-100 group-hover:bg-violet-100'
                        }`}>
                          <Icon className={`w-4 h-4 transition-colors ${
                            darkMode
                              ? 'text-slate-400 group-hover:text-violet-400'
                              : 'text-slate-500 group-hover:text-violet-500'
                          }`} />
                        </div>
                        <span className={`text-sm font-medium leading-relaxed ${
                          darkMode ? 'text-slate-300' : 'text-slate-700'
                        }`}>
                          {suggestion.text}
                        </span>
                      </div>
                      <div className={`absolute inset-0 bg-gradient-to-r opacity-0 group-hover:opacity-100 transition-opacity ${
                        darkMode
                          ? 'from-violet-500/0 via-violet-500/5 to-purple-500/0'
                          : 'from-violet-400/0 via-violet-400/5 to-purple-400/0'
                      }`}></div>
                    </button>
                  )
                })}
              </div>
            </div>
          ) : (
            <div className="space-y-6">
              {messages.map((message) => (
                <Message key={message.id} message={message} darkMode={darkMode} />
              ))}
              {isLoading && (
                <div className={`flex items-center gap-3 ${textSecondary}`}>
                  <Loader2 className="w-5 h-5 animate-spin" />
                  <span>Searching knowledge base...</span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Input Area */}
      <div className="border-t p-4 backdrop-blur-xl ${darkMode ? 'border-slate-800/50 bg-slate-900/30' : 'border-slate-200 bg-white/30'}">
        <div className="max-w-5xl mx-auto">
          <form onSubmit={handleSubmit} className="relative">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything about your engineering knowledge..."
              disabled={isLoading}
              className={`w-full pl-6 pr-14 py-4 backdrop-blur-xl border rounded-2xl focus:outline-none focus:ring-2 focus:border-transparent transition-all shadow-xl disabled:opacity-50 disabled:cursor-not-allowed ${
                darkMode
                  ? 'bg-slate-800/50 border-slate-700/50 text-white placeholder-slate-500 focus:ring-violet-500/50'
                  : 'bg-white/80 border-slate-200 text-slate-900 placeholder-slate-400 focus:ring-violet-400/50'
              }`}
            />
            <button 
              type="submit"
              disabled={isLoading || !input.trim()}
              className={`absolute right-2 top-1/2 -translate-y-1/2 p-2.5 rounded-xl transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed ${
                darkMode
                  ? 'bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 shadow-violet-500/25 hover:shadow-violet-500/40'
                  : 'bg-gradient-to-r from-violet-400 to-purple-500 hover:from-violet-500 hover:to-purple-600 shadow-violet-400/25 hover:shadow-violet-400/40'
              }`}
            >
              <Send className="w-5 h-5 text-white" />
            </button>
          </form>
          
          <div className="flex items-center justify-between mt-3 px-2">
            <p className={`text-xs ${textTertiary}`}>
              Press <kbd className={`px-2 py-0.5 rounded border text-xs ${
                darkMode 
                  ? 'bg-slate-800 border-slate-700 text-slate-400' 
                  : 'bg-slate-100 border-slate-300 text-slate-600'
              }`}>Enter</kbd> to send
            </p>
            <p className={`text-xs ${textTertiary}`}>
              Powered by NVIDIA AI
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}