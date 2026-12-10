import { Clock, Plus, Github, FileText, MessageSquare, Ticket } from 'lucide-react'

interface SidebarProps {
  isOpen: boolean
  darkMode: boolean
}

export default function Sidebar({ isOpen, darkMode }: SidebarProps) {
  // Mock data - replace with actual data from your backend
  const pastSearches = [
    { id: 1, query: "How do I deploy the frontend?", timestamp: "2 hours ago" },
    { id: 2, query: "What's the API migration status?", timestamp: "Yesterday" },
    { id: 3, query: "Find authentication bugs", timestamp: "2 days ago" },
    { id: 4, query: "Redis caching implementation", timestamp: "1 week ago" },
  ]

  const textPrimary = darkMode ? 'text-white' : 'text-slate-900'
  const textTertiary = darkMode ? 'text-slate-500' : 'text-slate-400'

  return (
    <aside className={`${isOpen ? 'w-80' : 'w-0'} transition-all duration-300 overflow-hidden border-r ${darkMode ? 'border-slate-800/50 bg-slate-900/30' : 'border-slate-200 bg-white/50'} backdrop-blur-xl flex flex-col`}>
      <div className="p-4 border-b border-slate-800/50">
        <button className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl ${darkMode ? 'bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700' : 'bg-gradient-to-r from-violet-400 to-purple-500 hover:from-violet-500 hover:to-purple-600'} text-white font-medium transition-all shadow-lg`}>
          <Plus className="w-5 h-5" />
          New Search
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        <div className="flex items-center gap-2 mb-3 px-2">
          <Clock className={`w-4 h-4 ${textTertiary}`} />
          <h3 className={`text-xs font-semibold uppercase tracking-wider ${textTertiary}`}>
            Recent Searches
          </h3>
        </div>
        
        <div className="space-y-1">
          {pastSearches.map((search) => (
            <button
              key={search.id}
              className={`w-full text-left p-3 rounded-lg transition-all group ${
                darkMode 
                  ? 'hover:bg-slate-800/60 border border-transparent hover:border-slate-700/50' 
                  : 'hover:bg-slate-100 border border-transparent hover:border-slate-200'
              }`}
            >
              <div className={`text-sm font-medium mb-1 line-clamp-2 ${textPrimary} group-hover:text-violet-400 transition-colors`}>
                {search.query}
              </div>
              <div className={`text-xs ${textTertiary}`}>
                {search.timestamp}
              </div>
            </button>
          ))}
        </div>
      </div>

      <div className={`p-4 border-t ${darkMode ? 'border-slate-800/50' : 'border-slate-200'}`}>
        <div className={`p-3 rounded-lg ${darkMode ? 'bg-slate-800/40' : 'bg-slate-100'}`}>
          <div className="flex items-center gap-2 mb-2">
            <div className={`w-1.5 h-1.5 rounded-full ${darkMode ? 'bg-emerald-400' : 'bg-emerald-500'} animate-pulse`}></div>
            <span className={`text-xs font-medium ${darkMode ? 'text-emerald-400' : 'text-emerald-600'}`}>4 Integrations Active</span>
          </div>
          <div className="flex gap-2">
            <div className={`w-6 h-6 rounded ${darkMode ? 'bg-slate-700' : 'bg-white'} flex items-center justify-center`}>
              <Github className="w-3.5 h-3.5" />
            </div>
            <div className={`w-6 h-6 rounded ${darkMode ? 'bg-slate-700' : 'bg-white'} flex items-center justify-center`}>
              <FileText className="w-3.5 h-3.5" />
            </div>
            <div className={`w-6 h-6 rounded ${darkMode ? 'bg-slate-700' : 'bg-white'} flex items-center justify-center`}>
              <MessageSquare className="w-3.5 h-3.5" />
            </div>
            <div className={`w-6 h-6 rounded ${darkMode ? 'bg-slate-700' : 'bg-white'} flex items-center justify-center`}>
              <Ticket className="w-3.5 h-3.5" />
            </div>
          </div>
        </div>
      </div>
    </aside>
  )
}