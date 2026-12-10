import { ExternalLink, ChevronDown, ChevronUp } from 'lucide-react'
import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useTypingAnimation } from '../hooks/useTypingAnimation'
import type { ChatMessage } from '../types/index'
import brydgeLogo from '../assets/icons/brydge_logo.svg'

interface MessageProps {
  message: ChatMessage
  darkMode: boolean
  shouldAnimate?: boolean
  onAnimationComplete?: () => void
}

export default function Message({ message, darkMode, shouldAnimate = false, onAnimationComplete }: MessageProps) {
  const isUser = message.role === 'user'
  const [isSourcesExpanded, setIsSourcesExpanded] = useState(false)
  
  // Use typing animation for assistant messages when shouldAnimate is true
  const { displayedText, isComplete } = useTypingAnimation({
    text: isUser || !shouldAnimate ? '' : message.content,
    speed: 10,
    showCursor: !isUser && shouldAnimate,
    cursorBlinkSpeed: 500
  })

  // Call onAnimationComplete when animation finishes
  React.useEffect(() => {
    if (shouldAnimate && isComplete && onAnimationComplete) {
      onAnimationComplete()
    }
  }, [shouldAnimate, isComplete, onAnimationComplete])

  return (
    <div className={`flex gap-4 ${isUser ? 'flex-row-reverse' : 'flex-row'}`} style={{ marginBottom: '1.5rem' }}>
      {/* Avatar - only show for assistant messages */}
      {!isUser && (
        <div className="flex-shrink-0 w-10 h-10 flex items-center justify-center">
          <div 
            className="w-8 h-8 rounded-lg bg-gradient-to-r from-violet-500 to-purple-600 flex items-center justify-center"
          >
            <img 
              src={brydgeLogo} 
              alt="Brydge" 
              className="w-6 h-6 invert"
            />
          </div>
        </div>
      )}

      {/* Message Content */}
      <div className={`flex-1 ${isUser ? 'flex justify-end' : ''}`}>
        <div className={`max-w-3xl ${isUser ? 'text-right' : ''}`}>
          {/* Message Bubble */}
          <div 
            className={`rounded-2xl ${
              isUser 
                ? 'bg-gradient-to-r from-violet-500 to-purple-600 text-white'
                : message.error
                ? darkMode
                  ? 'bg-red-900/20 border border-red-700 text-red-200'
                  : 'bg-red-50 border border-red-200 text-red-800'
                : darkMode
                  ? 'text-slate-100'
                  : 'text-slate-900'
            }`}
            style={
              isUser 
                ? { paddingLeft: '1.5rem', paddingRight: '1.5rem', paddingTop: '0.3rem', paddingBottom: '0.3rem' }
                : message.error
                ? { paddingLeft: '2.5rem', paddingRight: '2.5rem', paddingTop: '2rem', paddingBottom: '2rem' }
                : {}
            }
          >
            {isUser ? (
              <p className="text-white m-0">{message.content}</p>
            ) : (
              <div className={`prose ${darkMode ? 'prose-invert' : 'prose-slate'} prose-sm max-w-none`}>
                {shouldAnimate ? (
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      // Links
                      a: ({ node, ...props }) => (
                        <a {...props} className={darkMode ? 'text-violet-400 hover:text-violet-300 underline' : 'text-violet-600 hover:text-violet-700 underline'} target="_blank" rel="noopener noreferrer" />
                      ),
                      // Paragraphs
                      p: ({ node, ...props }) => (
                        <p {...props} className="mb-3 last:mb-0 leading-relaxed" />
                      ),
                      // Headings
                      h1: ({ node, ...props }) => (
                        <h1 {...props} className="text-2xl font-bold mb-3 mt-4" />
                      ),
                      h2: ({ node, ...props }) => (
                        <h2 {...props} className="text-xl font-bold mb-2 mt-3" />
                      ),
                      h3: ({ node, ...props }) => (
                        <h3 {...props} className="text-lg font-semibold mb-2 mt-3" />
                      ),
                      // Lists
                      ul: ({ node, ...props }) => (
                        <ul {...props} className="list-disc ml-5 mb-3 space-y-1" />
                      ),
                      ol: ({ node, ...props }) => (
                        <ol {...props} className="list-decimal ml-5 mb-3 space-y-1" />
                      ),
                      li: ({ node, ...props }) => (
                        <li {...props} className="leading-relaxed" />
                      ),
                      // Code blocks
                      code: ({ node, inline, ...props }: any) => (
                        inline 
                          ? <code {...props} className={`${darkMode ? 'bg-slate-700/80 text-violet-300' : 'bg-slate-200 text-violet-700'} px-1.5 py-0.5 rounded text-sm font-mono`} />
                          : <code {...props} className={`block ${darkMode ? 'bg-slate-900 border border-slate-700' : 'bg-slate-50 border border-slate-200'} p-4 rounded-xl text-sm font-mono overflow-x-auto leading-relaxed`} />
                      ),
                      // Blockquotes
                      blockquote: ({ node, ...props }) => (
                        <blockquote {...props} className={`border-l-4 ${darkMode ? 'border-violet-500 bg-slate-800/50' : 'border-violet-400 bg-slate-100'} pl-4 py-2 my-3 italic`} />
                      ),
                      // Horizontal rule
                      hr: ({ node, ...props }) => (
                        <hr {...props} className={`my-4 ${darkMode ? 'border-slate-700' : 'border-slate-300'}`} />
                      ),
                      // Tables
                      table: ({ node, ...props }) => (
                        <div className="overflow-x-auto my-3">
                          <table {...props} className={`min-w-full border ${darkMode ? 'border-slate-700' : 'border-slate-300'}`} />
                        </div>
                      ),
                      th: ({ node, ...props }) => (
                        <th {...props} className={`px-3 py-2 text-left font-semibold ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-slate-100 border-slate-300'} border`} />
                      ),
                      td: ({ node, ...props }) => (
                        <td {...props} className={`px-3 py-2 ${darkMode ? 'border-slate-700' : 'border-slate-300'} border`} />
                      ),
                    }}
                  >
                    {displayedText}
                  </ReactMarkdown>
                ) : (
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      // Links
                      a: ({ node, ...props }) => (
                        <a {...props} className={darkMode ? 'text-violet-400 hover:text-violet-300 underline' : 'text-violet-600 hover:text-violet-700 underline'} target="_blank" rel="noopener noreferrer" />
                      ),
                      // Paragraphs
                      p: ({ node, ...props }) => (
                        <p {...props} className="mb-3 last:mb-0 leading-relaxed" />
                      ),
                      // Headings
                      h1: ({ node, ...props }) => (
                        <h1 {...props} className="text-2xl font-bold mb-3 mt-4" />
                      ),
                      h2: ({ node, ...props }) => (
                        <h2 {...props} className="text-xl font-bold mb-2 mt-3" />
                      ),
                      h3: ({ node, ...props }) => (
                        <h3 {...props} className="text-lg font-semibold mb-2 mt-3" />
                      ),
                      // Lists
                      ul: ({ node, ...props }) => (
                        <ul {...props} className="list-disc ml-5 mb-3 space-y-1" />
                      ),
                      ol: ({ node, ...props }) => (
                        <ol {...props} className="list-decimal ml-5 mb-3 space-y-1" />
                      ),
                      li: ({ node, ...props }) => (
                        <li {...props} className="leading-relaxed" />
                      ),
                      // Code blocks
                      code: ({ node, inline, ...props }: any) => (
                        inline 
                          ? <code {...props} className={`${darkMode ? 'bg-slate-700/80 text-violet-300' : 'bg-slate-200 text-violet-700'} px-1.5 py-0.5 rounded text-sm font-mono`} />
                          : <code {...props} className={`block ${darkMode ? 'bg-slate-900 border border-slate-700' : 'bg-slate-50 border border-slate-200'} p-4 rounded-xl text-sm font-mono overflow-x-auto leading-relaxed`} />
                      ),
                      // Blockquotes
                      blockquote: ({ node, ...props }) => (
                        <blockquote {...props} className={`border-l-4 ${darkMode ? 'border-violet-500 bg-slate-800/50' : 'border-violet-400 bg-slate-100'} pl-4 py-2 my-3 italic`} />
                      ),
                      // Horizontal rule
                      hr: ({ node, ...props }) => (
                        <hr {...props} className={`my-4 ${darkMode ? 'border-slate-700' : 'border-slate-300'}`} />
                      ),
                      // Tables
                      table: ({ node, ...props }) => (
                        <div className="overflow-x-auto my-3">
                          <table {...props} className={`min-w-full border ${darkMode ? 'border-slate-700' : 'border-slate-300'}`} />
                        </div>
                      ),
                      th: ({ node, ...props }) => (
                        <th {...props} className={`px-3 py-2 text-left font-semibold ${darkMode ? 'bg-slate-800 border-slate-700' : 'bg-slate-100 border-slate-300'} border`} />
                      ),
                      td: ({ node, ...props }) => (
                        <td {...props} className={`px-3 py-2 ${darkMode ? 'border-slate-700' : 'border-slate-300'} border`} />
                      ),
                    }}
                  >
                    {message.content}
                  </ReactMarkdown>
                )}
              </div>
            )}
          </div>

          {/* Timestamp */}
          <p 
            className={`text-xs px-2 ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}
            style={{ marginTop: '0.5rem', marginBottom: '0.5rem' }}
          >
            {new Date(message.timestamp).toLocaleTimeString([], { 
              hour: '2-digit', 
              minute: '2-digit',
              timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone
            })}
          </p>

          {/* Sources */}
          {message.sources && message.sources.length > 0 && (
            <div className="space-y-2">
              <button
                onClick={() => setIsSourcesExpanded(!isSourcesExpanded)}
                className={`flex items-center gap-2 text-sm font-medium rounded-xl transition-colors ${
                  darkMode 
                    ? 'text-slate-400 hover:text-violet-400 hover:bg-slate-800/50' 
                    : 'text-slate-600 hover:text-violet-500 hover:bg-slate-100'
                }`}
                style={{ paddingLeft: '0.75rem', paddingRight: '0.75rem', paddingTop: '0.5rem', paddingBottom: '0.5rem', marginLeft: '-0.75rem' }}
              >
                {isSourcesExpanded ? (
                  <ChevronUp className="w-4 h-4" />
                ) : (
                  <ChevronDown className="w-4 h-4" />
                )}
                Sources: ({message.sources.length})
              </button>
              
              {isSourcesExpanded && (
                <div className="grid grid-cols-1" style={{ gap: '1rem' }}>
                  {message.sources.map((source, index) => (
                    <a
                      key={index}
                      href={source.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={`group flex items-start gap-3 border rounded-lg transition-colors ${
                        darkMode
                          ? 'bg-slate-800/50 border-slate-700 hover:border-blue-600'
                          : 'bg-white/50 border-slate-200 hover:border-blue-400 shadow-sm'
                      }`}
                      style={{ padding: '1.25rem' }}
                    >
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className={`text-xs font-medium uppercase ${darkMode ? 'text-blue-400' : 'text-blue-600'}`}>
                            {source.source}
                          </span>
                          {source.title && (
                            <span className={`text-sm font-medium truncate ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                              {source.title}
                            </span>
                          )}
                        </div>
                        <p className={`text-sm line-clamp-2 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                          {source.content.substring(0, 150)}...
                        </p>
                      </div>
                      <ExternalLink className={`w-4 h-4 flex-shrink-0 mt-1 transition-colors ${
                        darkMode 
                          ? 'text-slate-500 group-hover:text-blue-400' 
                          : 'text-slate-400 group-hover:text-blue-600'
                      }`} />
                    </a>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}