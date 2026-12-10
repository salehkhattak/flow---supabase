import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { 
  RefreshCw, 
  CheckCircle, 
  XCircle, 
  Clock,
  AlertCircle,
  Sun,
  Moon,
  User,
  LogOut,
  Settings,
  Loader2,
  Plus,
  Menu,
  X,
  ChevronDown,
  ChevronUp,
  Search,
  MessageSquare,
  Home
} from 'lucide-react'
import githubIcon from '../assets/icons/github.png'
import jiraIcon from '../assets/icons/jira.png'
import confluenceIcon from '../assets/icons/confluence.png'
import slackIcon from '../assets/icons/slack.png'
import brydgeLogo from '../assets/icons/brydge_logo.png'
import { getBrydges, triggerSync, disconnectBrydge } from '../lib/api'
import type { Brydge } from '../types/index'
import { useAuth } from '../contexts/AuthContext'
import { useDarkMode } from '../contexts/DarkModeContext'

const brydgeIcons: Record<string, string> = {
  github: githubIcon,
  jira: jiraIcon,
  confluence: confluenceIcon,
  slack: slackIcon,
}

const brydgeNames: Record<string, string> = {
  github: 'GitHub',
  jira: 'Jira',
  confluence: 'Confluence',
  slack: 'Slack',
}

// Helper function to get display name from full name
const getDisplayName = (fullName: string | null | undefined): string => {
  if (!fullName || fullName.trim() === '') return 'User'
  return fullName.trim()
}

function BrydgesPage() {
  const navigate = useNavigate()
  const { logout, user } = useAuth()
  const { darkMode, toggleDarkMode } = useDarkMode()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [brydges, setBrydges] = useState<Brydge[]>([])
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState<Record<number, boolean>>({})
  const [syncingAll, setSyncingAll] = useState(false)
  const [showInactive, setShowInactive] = useState(false)

  useEffect(() => {
    loadBrydges()
    document.title = 'Manage Brydges - Brydge'
    
    // Check for GitHub connection success
    const urlParams = new URLSearchParams(window.location.search)
    if (urlParams.get('github_connected') === 'true') {
      // Show success message
      alert('GitHub connected successfully!')
      
      // Clean up URL
      const newUrl = window.location.pathname
      window.history.replaceState({}, document.title, newUrl)
    }
    // Check for Slack connection success
    if (urlParams.get('slack_connected') === 'true') {
      alert('Slack connected successfully!')
      const newUrl = window.location.pathname
      window.history.replaceState({}, document.title, newUrl)
    }
  }, [])

  const loadBrydges = async () => {
    try {
      const data = await getBrydges()
      setBrydges(data)
    } catch (error) {
      console.error('Failed to load brydges:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleSync = async (brydgeId: number) => {
    setSyncing(prev => ({ ...prev, [brydgeId]: true }))
    try {
      await triggerSync(brydgeId)
      
      // Poll for sync progress with more frequent updates
      const pollInterval = setInterval(async () => {
        try {
          await loadBrydges()
          // Force re-render by updating state
          const updatedBrydges = await getBrydges()
          setBrydges(updatedBrydges)
          
          const brydge = updatedBrydges.find((b: Brydge) => b.id === brydgeId)
          if (brydge && brydge.sync_status !== 'syncing') {
            clearInterval(pollInterval)
            setSyncing(prev => ({ ...prev, [brydgeId]: false }))
          }
        } catch (error) {
          console.error('Error polling sync status:', error)
          clearInterval(pollInterval)
          setSyncing(prev => ({ ...prev, [brydgeId]: false }))
        }
      }, 500) // Poll every 500ms for more responsive updates
      
      // Clear interval after 60 seconds as fallback
      setTimeout(() => {
        clearInterval(pollInterval)
        setSyncing(prev => ({ ...prev, [brydgeId]: false }))
      }, 60000)
      
    } catch (error) {
      console.error('Sync failed:', error)
      setSyncing(prev => ({ ...prev, [brydgeId]: false }))
    }
  }

  const handleSyncAll = async () => {
    setSyncingAll(true)
    try {
      await Promise.all(
        brydges
          .filter(b => b.is_active)
          .map(b => triggerSync(b.id))
      )
      await loadBrydges()
    } catch (error) {
      console.error('Sync all failed:', error)
    } finally {
      setSyncingAll(false)
    }
  }

  const handleConnect = async (type: string) => {
    const apiUrl = import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '' : 'http://localhost:8000')
    const token = localStorage.getItem('auth_token')
    
    try {
      const response = await fetch(`${apiUrl}/api/oauth/${type}/authorize`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      })
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }
      
      const data = await response.json()
      
      if (data.authorization_url) {
        window.location.href = data.authorization_url
      } else {
        console.error('No authorization URL received')
        alert(`Failed to initiate ${brydgeNames[type]} OAuth. Please try again.`)
      }
    } catch (error) {
      console.error('Error initiating OAuth:', error)
      alert(`Failed to connect to ${brydgeNames[type]}. Please try again.`)
    }
  }

  const handleDisconnect = async (brydgeId: number) => {
    if (confirm('Are you sure you want to disconnect this brydge? This will remove all synced data.')) {
      try {
        await disconnectBrydge(brydgeId)
        
        // Clear only GitHub-specific browser storage
        // GitHub stores authorization in various places that might persist
        try {
          // Clear GitHub-specific localStorage keys
          Object.keys(localStorage).forEach(key => {
            if (key.toLowerCase().includes('github')) {
              localStorage.removeItem(key)
            }
          })
          
          // Clear GitHub-specific sessionStorage keys
          Object.keys(sessionStorage).forEach(key => {
            if (key.toLowerCase().includes('github')) {
              sessionStorage.removeItem(key)
            }
          })
          
          // Clear GitHub-specific cookies (more targeted approach)
          const cookies = document.cookie.split(";")
          cookies.forEach(function(cookie) {
            const cookieName = cookie.split("=")[0].trim()
            if (cookieName.toLowerCase().includes('github')) {
              document.cookie = cookieName + "=;expires=" + new Date().toUTCString() + ";path=/;domain=" + window.location.hostname
              document.cookie = cookieName + "=;expires=" + new Date().toUTCString() + ";path=/"
            }
          })
          
          console.log('Cleared GitHub-specific browser storage')
        } catch (storageError) {
          console.warn('Failed to clear GitHub browser storage:', storageError)
        }
        
        // Reload brydges to reflect the disconnection
        await loadBrydges()
        console.log('Brydge disconnected successfully')
      } catch (error) {
        console.error('Failed to disconnect brydge:', error)
        alert('Failed to disconnect brydge. Please try again.')
      }
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  const formatLastSync = (date: string | null) => {
    if (!date) return 'Never synced'
    // Ensure the date string is treated as UTC if it doesn't have timezone info
    const dateStr = date.includes('T') && !date.includes('Z') && !date.includes('+') ? date + 'Z' : date
    const syncDate = new Date(dateStr)
    const now = new Date()
    const diffMs = now.getTime() - syncDate.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMins / 60)
    const diffDays = Math.floor(diffHours / 24)

    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    return `${diffDays}d ago`
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="w-5 h-5 text-emerald-400" />
      case 'syncing':
        return <Loader2 className="w-5 h-5 text-blue-400 animate-spin" />
      case 'failed':
        return <XCircle className="w-5 h-5 text-red-400" />
      default:
        return <Clock className="w-5 h-5 text-slate-400" />
    }
  }

  const activeBrydgesCount = brydges.filter(b => b.is_active).length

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
                  onClick={() => navigate('/chat')}
                  style={{ padding: '0.875rem 1rem' }}
                  className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
                >
                  <Search className="w-4 h-4" />
                  Search
                </button>
                <button 
                  onClick={() => navigate('/chat')}
                  style={{ padding: '0.875rem 1rem' }}
                  className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
                >
                  <MessageSquare className="w-4 h-4" />
                  Ask
                </button>
              </div>
            </div>
            
            <div className="flex-1"></div>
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
                onClick={() => navigate('/chat')}
                style={{ padding: '0.9rem' }}
                className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
              >
                <Search size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
              </button>
              <button 
                onClick={() => navigate('/chat')}
                style={{ padding: '0.9rem' }}
                className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
              >
                <MessageSquare size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
              </button>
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
                     <div style={{ marginBottom: '1rem' }} className="flex items-center gap-3">
                       <div className={`w-2 h-2 rounded-full ${activeBrydgesCount > 0 ? (darkMode ? 'bg-emerald-400' : 'bg-emerald-500') : (darkMode ? 'bg-red-400' : 'bg-red-500')} ${activeBrydgesCount > 0 ? 'animate-pulse' : ''}`}></div>
                       <span className={`text-xs font-medium ${activeBrydgesCount > 0 ? (darkMode ? 'text-emerald-400' : 'text-emerald-600') : (darkMode ? 'text-red-400' : 'text-red-600')}`}>
                         {activeBrydgesCount} {activeBrydgesCount === 1 ? 'Brydge' : 'Brydges'} Active
                       </span>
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
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header 
          className="flex items-center justify-between"
          style={{ padding: '1.5rem 2rem' }}
        >
          <button 
            onClick={() => navigate('/')}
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
              <h1 className={`text-xl font-bold transition-colors ${darkMode ? 'text-white group-hover:text-violet-400' : 'text-slate-900 group-hover:text-violet-600'}`}>Brydge</h1>
              <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>AI Knowledge Hub</p>
            </div>
          </button>
          
          <div className="flex items-center gap-3 relative">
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
              className="relative"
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

        {/* Content */}
        <div className="flex-1 overflow-y-auto" style={{ padding: '2rem 6rem 2rem 6rem' }}>
          <div>
            {/* Page Header */}
            <div style={{ marginBottom: '3rem' }}>
              <h2 className={`text-3xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`} style={{ marginBottom: '1rem' }}>
                Manage Brydges
              </h2>
              <p className={`text-lg ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                Connect your tools to build your AI knowledge hub
              </p>
            </div>

            {/* Sync All Button */}
            <div style={{ marginBottom: '3rem' }}>
              <button
                onClick={handleSyncAll}
                disabled={syncingAll || activeBrydgesCount === 0}
                className="flex items-center gap-3 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                style={{ padding: '1rem 2rem' }}
              >
                {syncingAll ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <RefreshCw className="w-5 h-5" />
                )}
                Sync All Brydges
              </button>
            </div>

            {/* Loading State */}
            {loading ? (
              <div className="flex items-center justify-center py-20">
                <Loader2 className={`w-8 h-8 animate-spin ${darkMode ? 'text-slate-400' : 'text-slate-600'}`} />
              </div>
            ) : (
              <div className="space-y-8">
                {/* Active Brydges Section */}
                <div>
                  <h3 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`} style={{ marginBottom: '1.5rem' }}>
                    Active Brydges ({activeBrydgesCount})
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-2" style={{ gap: '2rem' }}>
                    {['github', 'jira', 'confluence', 'slack'].map(type => {
                      const brydge = brydges.find(b => b.brydge_type === type)
                      const iconSrc = brydgeIcons[type]
                      const isConnected = brydge?.is_active
                      const isSyncing = brydge && syncing[brydge.id]

                      // Only show active brydges in this section
                      if (!isConnected) return null

                      return (
                        <div
                          key={type}
                          className={`rounded-2xl transition-all flex flex-col justify-center ${
                            darkMode
                              ? 'bg-slate-900'
                              : 'bg-white shadow-sm'
                          }`}
                          style={{ padding: '2rem 2rem 2rem 2rem' }}
                        >
                          {/* Header */}
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4">
                              <div className={`w-14 h-14 rounded-xl flex items-center justify-center ${
                                darkMode ? 'bg-slate-800' : 'bg-slate-100'
                              }`}>
                                <img 
                                  src={iconSrc} 
                                  alt={type}
                                  className={`w-7 h-7 ${
                                    type === 'github' && darkMode ? 'invert' : ''
                                  }`}
                                />
                              </div>
                              <div>
                                <h3 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                                  {brydgeNames[type]}
                                </h3>
                                <div className="flex items-center gap-2 mt-1">
                                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                                  <span className={`text-sm ${darkMode ? 'text-emerald-400' : 'text-emerald-600'}`}>
                                    Connected
                                  </span>
                                </div>
                              </div>
                            </div>

                            <div className="flex items-center gap-3">
                              {brydge && brydge.sync_status !== 'syncing' && (
                                <div className="flex items-center gap-2">
                                  {getStatusIcon(brydge.sync_status)}
                                </div>
                              )}
                              
                              {/* Actions */}
                              <button
                                onClick={() => handleSync(brydge!.id)}
                                disabled={isSyncing || brydge.sync_status === 'syncing'}
                                className={`flex items-center justify-center gap-2 px-4 rounded-xl font-medium transition-all ${
                                  darkMode
                                    ? 'bg-slate-800 hover:bg-slate-700 text-white'
                                    : 'bg-slate-100 hover:bg-slate-200 text-slate-900'
                                } disabled:opacity-50 disabled:cursor-not-allowed`}
                                style={{ padding: '0.975rem 1rem' }}
                              >
                                {(isSyncing || brydge.sync_status === 'syncing') ? (
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                  <RefreshCw className="w-4 h-4" />
                                )}
                                Sync Now
                              </button>
                              <button
                                onClick={() => handleDisconnect(brydge!.id)}
                                className={`px-4 rounded-xl font-medium transition-all ${
                                  darkMode
                                    ? 'bg-red-900/20 hover:bg-red-900/30 text-red-400'
                                    : 'bg-red-50 hover:bg-red-100 text-red-600'
                                }`}
                                style={{ padding: '0.975rem 1rem' }}
                              >
                                Disconnect
                              </button>
                            </div>
                          </div>

                          {/* Last Sync Info / Progress Bar */}
                          {brydge && (
                            <div style={{ marginTop: '1rem' }}>
                              {brydge.sync_status === 'syncing' ? (
                                // Progress bar during sync
                                <div className="space-y-2">
                                  <div className="flex items-center justify-between text-sm">
                                    <span className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
                                      Syncing...
                                    </span>
                                    <span className={`font-medium ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                                      {brydge.sync_progress}%
                                    </span>
                                  </div>
                                  <div className={`w-full rounded-full h-2 ${
                                    darkMode ? 'bg-slate-700' : 'bg-slate-200'
                                  }`}>
                                    <div 
                                      className="bg-gradient-to-r from-violet-500 to-purple-600 h-2 rounded-full transition-all duration-300 ease-in-out"
                                      style={{ width: `${brydge.sync_progress}%` }}
                                    ></div>
                                  </div>
                                </div>
                              ) : (
                                // Last synced info when not syncing
                                <div className="flex items-center justify-between text-sm">
                              <span className={darkMode ? 'text-slate-400' : 'text-slate-600'}>
                                Last synced:
                              </span>
                              <span className={`font-medium ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                                {formatLastSync(brydge.last_sync_at)}
                              </span>
                                </div>
                              )}
                            </div>
                          )}

                          {/* Error Message */}
                          {brydge?.sync_error && (
                            <div className={`mt-4 p-3 rounded-lg ${
                              darkMode ? 'bg-red-900/20 border border-red-700' : 'bg-red-50 border border-red-200'
                            }`}>
                              <p className={`text-sm ${darkMode ? 'text-red-400' : 'text-red-600'}`}>
                                {brydge.sync_error}
                              </p>
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>

                {/* Inactive Brydges Section */}
                <div style={{ marginTop: '2rem' }}>
                  <div className={`border-t ${darkMode ? 'border-slate-800' : 'border-slate-200'}`} style={{ marginBottom: '1.5rem' }}></div>
                  <button
                    onClick={() => setShowInactive(!showInactive)}
                    className={`group inline-flex items-center gap-3 rounded-xl transition-all ${
                      darkMode 
                        ? 'hover:bg-slate-800' 
                        : 'hover:bg-slate-100'
                    }`}
                    style={{ padding: '0.5rem 0.75rem' }}
                  >
                    <h3 className={`text-lg font-medium transition-colors ${
                      showInactive 
                        ? darkMode ? 'text-white' : 'text-slate-900'
                        : darkMode ? 'text-slate-400' : 'text-slate-500'
                    } group-hover:text-violet-400`}>
                      Inactive Brydges
                    </h3>
                    {showInactive ? (
                      <ChevronUp className={`w-5 h-5 transition-colors ${
                        darkMode ? 'text-white' : 'text-slate-900'
                      } group-hover:text-violet-400`} />
                    ) : (
                      <ChevronDown className={`w-5 h-5 transition-colors ${
                        darkMode ? 'text-slate-400' : 'text-slate-500'
                      } group-hover:text-violet-400`} />
                    )}
                  </button>

                  {/* Collapsible Inactive Brydges */}
                  <div className={`overflow-hidden transition-all duration-300 ease-in-out ${
                    showInactive ? 'max-h-screen opacity-100 mt-4' : 'max-h-0 opacity-0'
                  }`} style={{ marginTop: showInactive ? '1.5rem' : '0' }}>
                    <div className="grid grid-cols-1 md:grid-cols-2" style={{ gap: '2rem' }}>
                      {['github', 'jira', 'confluence', 'slack'].map(type => {
                        const brydge = brydges.find(b => b.brydge_type === type)
                        const iconSrc = brydgeIcons[type]
                        const isConnected = brydge?.is_active

                        // Only show inactive brydges in this section
                        if (isConnected) return null

                        return (
                          <div
                            key={type}
                            className={`rounded-2xl transition-all flex flex-col justify-center ${
                              darkMode
                                ? 'bg-slate-900'
                                : 'bg-white shadow-sm'
                            }`}
                            style={{ padding: '2rem 2rem 2rem 2rem' }}
                          >
                            {/* Header */}
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-4">
                                <div className={`w-14 h-14 rounded-xl flex items-center justify-center ${
                                  darkMode ? 'bg-slate-800' : 'bg-slate-100'
                                }`}>
                                  <img 
                                    src={iconSrc} 
                                    alt={type}
                                    className={`w-7 h-7 opacity-30 ${
                                      type === 'github' && darkMode ? 'invert' : ''
                                    }`}
                                  />
                                </div>
                                <div>
                                  <h3 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                                    {brydgeNames[type]}
                                  </h3>
                                  <div className="flex items-center gap-2 mt-1">
                                    <AlertCircle className="w-4 h-4 text-slate-400" />
                                    <span className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>
                                      Not connected
                                    </span>
                                  </div>
                                </div>
                              </div>

                              <div className="flex items-center gap-3">
                                <button
                                  onClick={() => handleConnect(type)}
                                  className="flex items-center justify-center gap-2 px-4 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all"
                                  style={{ padding: '0.975rem 1rem' }}
                                >
                                  <Plus className="w-4 h-4" />
                                  Connect
                                </button>
                              </div>
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default BrydgesPage