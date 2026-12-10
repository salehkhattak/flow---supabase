import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { 
  Sun, 
  Moon, 
  Search, 
  MessageSquare, 
  Sparkles, 
  TrendingUp, 
  AlertTriangle,
  User,
  LogOut,
  Settings,
  Menu,
  X,
  Clock,
  RefreshCw
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useDarkMode } from '../contexts/DarkModeContext'
import { getDashboardDigest, getDashboardActions, clearDashboardCache, refreshDashboardDigest, refreshDashboardActions, getBrydges, type DigestItem, type ActionItem } from '../lib/api'
import brydgeLogo from '../assets/icons/brydge_logo.png'
import githubIcon from '../assets/icons/github.png'
import jiraIcon from '../assets/icons/jira.png'
import confluenceIcon from '../assets/icons/confluence.png'
import slackIcon from '../assets/icons/slack.png'

// Helper function to get display name from full name
const getDisplayName = (fullName: string | null | undefined): string => {
  if (!fullName || fullName.trim() === '') return 'User'
  return fullName.trim()
}

// Helper function to get greeting based on time
const getGreeting = (): string => {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good Morning'
  if (hour < 17) return 'Good Afternoon'
  return 'Good Evening'
}

// Helper function to format time
const getCurrentTime = (): string => {
  return new Date().toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true
  })
}

// Helper function to get a clean display name from a URL
const getLinkDisplayName = (url: string): string => {
  try {
    const urlObj = new URL(url)
    const hostname = urlObj.hostname
    
    // Handle common platforms
    if (hostname.includes('github.com')) {
      const pathParts = urlObj.pathname.split('/').filter(Boolean)
      if (pathParts.length >= 2) {
        return `${pathParts[0]}/${pathParts[1]}`
      }
      return 'GitHub'
    } else if (hostname.includes('slack.com')) {
      return 'Slack'
    } else if (hostname.includes('atlassian.net')) {
      return 'Jira'
    } else if (hostname.includes('confluence')) {
      return 'Confluence'
    } else {
      // For other URLs, use the hostname without www
      return hostname.replace(/^www\./, '')
    }
  } catch {
    // If URL parsing fails, return a truncated version
    return url.length > 30 ? url.substring(0, 30) + '...' : url
  }
}

function DashboardPage() {
  const navigate = useNavigate()
  const { logout, user } = useAuth()
  const { darkMode, toggleDarkMode } = useDarkMode()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [searchInput, setSearchInput] = useState('')
  const [digestItems, setDigestItems] = useState<DigestItem[]>([])
  const [actionItems, setActionItems] = useState<ActionItem[]>([])
  const [loading, setLoading] = useState(true)
  const [refreshingDigest, setRefreshingDigest] = useState(false)
  const [refreshingActions, setRefreshingActions] = useState(false)
  const [currentTime, setCurrentTime] = useState(getCurrentTime())
  const [activeBrydgesCount, setActiveBrydgesCount] = useState(0)
  const [brydges, setBrydges] = useState<any[]>([])
  const [showQuickActionsDropdown, setShowQuickActionsDropdown] = useState(false)
  const shimmerStyleInjectedRef = useRef(false)

  // Update time every minute
  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(getCurrentTime())
    }, 60000)
    return () => clearInterval(timer)
  }, [])

  // Inject shimmer keyframes once
  useEffect(() => {
    if (shimmerStyleInjectedRef.current) return
    const styleEl = document.createElement('style')
    styleEl.textContent = `
      @keyframes shimmer { 0% { transform: translateX(-100%); } 100% { transform: translateX(100%); } }
      .animate-shimmer { animation: shimmer 2s infinite; }
    `
    document.head.appendChild(styleEl)
    shimmerStyleInjectedRef.current = true
    return () => {
      if (styleEl && styleEl.parentNode) {
        styleEl.parentNode.removeChild(styleEl)
      }
    }
  }, [])

  // Fetch dashboard data
  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        setLoading(true)
        // Clear cache to ensure we get fresh data with the new timestamp logic
        await clearDashboardCache()
        const [digestResponse, actionsResponse, brydgesData] = await Promise.all([
          getDashboardDigest(),
          getDashboardActions(),
          getBrydges()
        ])
        setDigestItems(digestResponse.items)
        setActionItems(actionsResponse.items)
        setBrydges(brydgesData)
        
        const activeCount = brydgesData.filter((brydge: any) => brydge.is_active).length
        setActiveBrydgesCount(activeCount)
      } catch (error) {
        console.error('Error fetching dashboard data:', error)
        // Set empty arrays on error
        setDigestItems([])
        setActionItems([])
      } finally {
        setLoading(false)
      }
    }

    fetchDashboardData()
    document.title = 'Brydge Dashboard'
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  const handleRefreshDigest = async () => {
    try {
      setRefreshingDigest(true)
      const response = await refreshDashboardDigest()
      setDigestItems(response.items)
    } catch (error) {
      console.error('Error refreshing digest:', error)
    } finally {
      setRefreshingDigest(false)
    }
  }

  const handleRefreshActions = async () => {
    try {
      setRefreshingActions(true)
      const response = await refreshDashboardActions()
      setActionItems(response.items)
    } catch (error) {
      console.error('Error refreshing actions:', error)
    } finally {
      setRefreshingActions(false)
    }
  }

  const handleSearch = () => {
    if (searchInput.trim()) {
      navigate(`/search?q=${encodeURIComponent(searchInput)}`)
    }
  }

  const handleAsk = () => {
    if (searchInput.trim()) {
      navigate(`/chat?q=${encodeURIComponent(searchInput)}&action=ask`)
    }
  }

  const handleFixAction = (actionItem: string) => {
    const message = `Analyze, Troubleshoot, and Fix, the following issue with Brydge Agents: ${actionItem}`
    navigate(`/chat?q=${encodeURIComponent(message)}&action=ask`)
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleAsk()
    }
  }

  const getSourceIcon = (source: string) => {
    const icons: Record<string, string> = {
      github: githubIcon,
      jira: jiraIcon,
      confluence: confluenceIcon,
      slack: slackIcon,
    }
    return icons[source.toLowerCase()] || githubIcon
  }

  const getPriorityColor = (priority: string) => {
    return priority === 'HIGH' ? 'text-red-500' : 'text-yellow-500'
  }

  const getPriorityBulletColor = (priority: string) => {
    return priority === 'HIGH' ? 'bg-red-500' : 'bg-yellow-500'
  }

  return (
    <div
      className={`landing-reset min-h-screen transition-colors duration-300 ${darkMode ? 'bg-slate-950' : 'bg-white'} relative overflow-hidden`}
    >
      {/* Animated Background Elements */}
      <div className="fixed inset-0 pointer-events-none z-0" style={{ overflow: 'hidden' }}>
        {/* Gradient Orbs */}
        <div
          className={`absolute top-0 right-0 w-[500px] h-[500px] rounded-full blur-[120px] opacity-30 ${
            darkMode ? 'bg-violet-500' : 'bg-violet-300'
          } animate-pulse`}
          style={{ animationDuration: '8s' }}
        ></div>
        <div
          className={`absolute bottom-0 left-0 w-[400px] h-[400px] rounded-full blur-[100px] opacity-20 ${
            darkMode ? 'bg-purple-500' : 'bg-purple-300'
          } animate-pulse`}
          style={{ animationDuration: '6s', animationDelay: '2s' }}
        ></div>
        <div
          className={`absolute top-1/2 left-1/2 w-[300px] h-[300px] rounded-full blur-[90px] opacity-10 ${
            darkMode ? 'bg-blue-500' : 'bg-blue-300'
          } animate-pulse`}
          style={{ animationDuration: '10s', animationDelay: '4s' }}
        ></div>

        {/* Grid Pattern */}
        <div
          className={`absolute inset-0 ${darkMode ? 'opacity-[0.03]' : 'opacity-[0.02]'}`}
          style={{ 
            backgroundImage: `linear-gradient(${darkMode ? '#fff' : '#000'} 1px, transparent 1px), linear-gradient(90deg, ${
              darkMode ? '#fff' : '#000'
            } 1px, transparent 1px)`,
            backgroundSize: '50px 50px',
            backgroundRepeat: 'repeat',
            backgroundPosition: 'center center'
          }}
        ></div>
      </div>

      {/* Sidebar */}
      <aside 
        className={`${sidebarOpen ? 'w-80' : 'w-16'} transition-all duration-300 ${
          darkMode ? 'bg-slate-900 border-slate-800' : 'bg-white border-slate-200'
        } border-r flex flex-col fixed left-0 top-0 h-full z-40`}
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
              <div className="grid grid-cols-2 gap-3">
                <button 
                  onClick={() => navigate('/search')}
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
            
            <div style={{ padding: '1.5rem' }} className="flex-1 overflow-y-auto">
              <div style={{ marginBottom: '1.5rem', paddingLeft: '0.25rem' }} className="flex items-center gap-3">
                <Clock className={`w-4 h-4 ${darkMode ? 'text-slate-500' : 'text-slate-400'}`} />
                <h3 className={`text-xs font-semibold uppercase tracking-wider ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                  Quick Actions
                </h3>
              </div>
              
              <div className="space-y-3">
                <button
                  onClick={() => navigate('/chat')}
                  style={{ padding: '1rem' }}
                  className={`w-full text-left rounded-xl transition-all group ${
                    darkMode 
                      ? 'hover:bg-slate-800 border border-transparent hover:border-slate-700' 
                      : 'hover:bg-slate-100 border border-transparent hover:border-slate-200'
                  }`}
                >
                  <div style={{ marginBottom: '0.375rem' }} className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                    Brydge Agents
                  </div>
                  <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                    Workflow automation grounded in your Brydge knowledge base
                  </div>
                </button>

                <button
                  onClick={() => navigate('/brydges')}
                  style={{ padding: '1rem' }}
                  className={`w-full text-left rounded-xl transition-all group ${
                    darkMode 
                      ? 'hover:bg-slate-800 border border-transparent hover:border-slate-700' 
                      : 'hover:bg-slate-100 border border-transparent hover:border-slate-200'
                  }`}
                >
                  <div style={{ marginBottom: '0.375rem' }} className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                    Manage Brydges
                  </div>
                  <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                    Connect and sync your tools to your Brydge knowledge base
                  </div>
                </button>
              </div>
            </div>
          </>
        ) : (
          <>
            <div className="flex flex-col items-center" style={{ paddingTop: '0.125rem', paddingBottom: '0.75rem', gap: '0.125rem' }}>
              <button 
                onClick={() => navigate('/search')}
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
              
              <div 
                className="relative"
                onMouseEnter={() => setShowQuickActionsDropdown(true)}
                onMouseLeave={() => setShowQuickActionsDropdown(false)}
              >
                <button
                  onClick={() => setSidebarOpen(true)}
                  style={{ padding: '0.9rem' }}
                  className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
                >
                  <Clock size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
                </button>
                
                {showQuickActionsDropdown && (
                  <div 
                    className={`absolute left-full top-0 ml-2 w-64 rounded-xl shadow-xl z-50 ${
                      darkMode ? 'bg-slate-900/90' : 'bg-white/90'
                    } backdrop-blur-md`}
                    style={{ padding: '1rem' }}
                    onMouseEnter={() => setShowQuickActionsDropdown(true)}
                    onMouseLeave={() => setShowQuickActionsDropdown(false)}
                  >
                    <div className="space-y-3">
                      <button
                        onClick={() => navigate('/chat')}
                        style={{ padding: '1rem' }}
                        className={`w-full text-left rounded-xl transition-all group ${
                          darkMode 
                            ? 'hover:bg-slate-800' 
                            : 'hover:bg-slate-100'
                        }`}
                      >
                        <div style={{ marginBottom: '0.375rem' }} className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                          Brydge Agents
                        </div>
                        <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                          Workflow automation grounded in your Brydge knowledge base
                        </div>
                      </button>

                      <button
                        onClick={() => navigate('/brydges')}
                        style={{ padding: '1rem' }}
                        className={`w-full text-left rounded-xl transition-all group ${
                          darkMode 
                            ? 'hover:bg-slate-800' 
                            : 'hover:bg-slate-100'
                        }`}
                      >
                        <div style={{ marginBottom: '0.375rem' }} className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                          Manage Brydges
                        </div>
                        <div className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                          Connect and sync your tools to your Brydge knowledge base
                        </div>
                      </button>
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
                  const iconSrc = getSourceIcon(type)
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
      <div className={`flex-1 transition-all duration-300 ${sidebarOpen ? 'ml-80' : 'ml-16'}`}>
        {/* Header */}
        <header 
          className="fixed top-0 right-0 z-30 flex items-center justify-between"
          style={{ 
            left: sidebarOpen ? '20rem' : '4rem',
            padding: '1.25rem 2rem',
            paddingBottom: '2rem'
          }}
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
              <h1 className={`text-xl font-bold transition-colors ${darkMode ? 'text-white group-hover:text-violet-400' : 'text-slate-900 group-hover:text-violet-600'}`}>Brydge Dashboard</h1>
              <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>AI Knowledge Hub</p>
            </div>
          </button>
          
          <div className="flex items-center gap-3 relative z-20">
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

        {/* Main Dashboard Content */}
        <div className="relative z-10 min-h-screen flex items-center justify-center" style={{ paddingTop: '6rem', paddingBottom: '2rem' }}>
          <div className="max-w-7xl mx-auto px-4 sm:px-6 w-full">
            {/* Greeting Section */}
            <div className="text-center mb-12">
              <h1
                className={`text-5xl md:text-6xl font-bold mb-6 leading-tight ${
                  darkMode
                    ? 'bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent'
                    : 'bg-gradient-to-r from-slate-900 via-violet-600 to-purple-600 bg-clip-text text-transparent'
                }`}
              >
                {getGreeting()}, {getDisplayName(user?.full_name)}
              </h1>
              <p className={`text-xl mb-8 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                {currentTime}
              </p>
            </div>

            {/* Search Section */}
            <div className="max-w-4xl mx-auto mb-16">
              <div className="relative">
                <input
                  type="text"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  onKeyPress={handleKeyPress}
                  placeholder="Search or Ask anything across your Brydge knowledge base..."
                  style={{ paddingLeft: '1.25rem', paddingRight: '1.25rem', paddingTop: '1rem', paddingBottom: '1rem' }}
                  className={`w-full text-base border rounded-2xl focus:outline-none focus:ring-2 focus:border-transparent transition-all shadow-sm ${
                    darkMode
                      ? 'bg-slate-800/30 border-slate-700/50 text-white placeholder-slate-500 focus:ring-violet-500 focus:bg-slate-800 focus:border-slate-700'
                      : 'bg-white/30 border-slate-200/50 text-slate-900 placeholder-slate-400 focus:ring-violet-400 focus:bg-white focus:border-slate-200'
                  }`}
                />
                <div className="absolute right-3 top-1/2 -translate-y-1/2 flex gap-2">
                  <button 
                    onClick={handleSearch}
                    disabled={!searchInput.trim()}
                    className="rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed text-white"
                  >
                    <div className="flex items-center gap-2 px-4 py-3">
                      <Search className="w-4 h-4" />
                      <span className="text-sm font-medium">Search</span>
                    </div>
                  </button>
                  <button 
                    onClick={handleAsk}
                    disabled={!searchInput.trim()}
                    className="rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed text-white"
                  >
                    <div className="flex items-center gap-2 px-4 py-3">
                      <MessageSquare className="w-4 h-4" />
                      <span className="text-sm font-medium">Ask</span>
                    </div>
                  </button>
                </div>
              </div>
            </div>

            {/* Dashboard Cards */}
            <div className="grid lg:grid-cols-2 gap-8">
              {/* Digest Section */}
              <div
                className={`relative rounded-2xl border overflow-hidden shadow-xl backdrop-blur-md ${
                  darkMode ? 'bg-slate-900/50 border-slate-800/50' : 'bg-white/50 border-slate-200/50'
                }`}
              >
                <div className="p-6">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <TrendingUp className={`w-5 h-5 ${darkMode ? 'text-violet-400' : 'text-violet-600'}`} />
                      <div>
                        <h2 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>Digest</h2>
                        <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>While you were away...</p>
                      </div>
                    </div>
                    <button
                      onClick={handleRefreshDigest}
                      disabled={refreshingDigest}
                      className={`p-2 rounded-lg transition-colors ${
                        darkMode 
                          ? 'hover:bg-slate-700 text-slate-400 hover:text-violet-400' 
                          : 'hover:bg-slate-100 text-slate-500 hover:text-violet-600'
                      } ${refreshingDigest ? 'opacity-50 cursor-not-allowed' : ''}`}
                    >
                      <RefreshCw className={`w-4 h-4 ${refreshingDigest ? 'animate-spin' : ''}`} />
                    </button>
                  </div>
                  
                  {loading ? (
                    <div className="space-y-4">
                      {[1, 2, 3, 4].map((i) => (
                        <div key={i} className="flex items-start gap-3">
                          <div className="w-2 h-2 rounded-full bg-violet-500 mt-2 flex-shrink-0"></div>
                          <div className="flex-1">
                            <div className={`h-4 bg-slate-300 rounded animate-pulse mb-2 ${darkMode ? 'bg-slate-700' : 'bg-slate-300'}`}></div>
                            <div className={`h-3 bg-slate-200 rounded animate-pulse w-1/2 ${darkMode ? 'bg-slate-600' : 'bg-slate-200'}`}></div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : digestItems.length > 0 ? (
                    <div className="space-y-4">
                      {digestItems.map((item, index) => (
                        <div key={index} className="flex items-start gap-3">
                          <div className="w-2 h-2 rounded-full bg-violet-500 mt-2 flex-shrink-0"></div>
                          <div className="flex-1">
                            <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                              {item.description}
                            </p>
                            <div className="flex items-center gap-2 mt-1">
                              <span className="text-violet-500 text-xs font-medium">{item.source}</span>
                              <span className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                                {item.timestamp}
                              </span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className={`text-center py-8 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                      <Sparkles className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p>No recent activity to show</p>
                    </div>
                  )}
                </div>
              </div>

              {/* Needs Action Section */}
              <div
                className={`relative rounded-2xl border overflow-hidden shadow-xl backdrop-blur-md ${
                  darkMode ? 'bg-slate-900/50 border-slate-800/50' : 'bg-white/50 border-slate-200/50'
                }`}
              >
                <div className="p-6">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <AlertTriangle className={`w-5 h-5 ${darkMode ? 'text-orange-400' : 'text-orange-600'}`} />
                      <div>
                        <h2 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>Needs Action</h2>
                        <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>You may want to look into these soon</p>
                      </div>
                    </div>
                    <button
                      onClick={handleRefreshActions}
                      disabled={refreshingActions}
                      className={`p-2 rounded-lg transition-colors ${
                        darkMode 
                          ? 'hover:bg-slate-700 text-slate-400 hover:text-orange-400' 
                          : 'hover:bg-slate-100 text-slate-500 hover:text-orange-600'
                      } ${refreshingActions ? 'opacity-50 cursor-not-allowed' : ''}`}
                    >
                      <RefreshCw className={`w-4 h-4 ${refreshingActions ? 'animate-spin' : ''}`} />
                    </button>
                  </div>
                  
                  {loading ? (
                    <div className="space-y-4">
                      {[1, 2, 3, 4, 5].map((i) => (
                        <div key={i} className="flex items-start gap-3">
                          <div className={`w-2 h-2 rounded-full mt-2 flex-shrink-0 ${i <= 2 ? 'bg-red-500' : 'bg-yellow-500'}`}></div>
                          <div className="flex-1">
                            <div className={`h-4 bg-slate-300 rounded animate-pulse mb-2 ${darkMode ? 'bg-slate-700' : 'bg-slate-300'}`}></div>
                            <div className={`h-3 bg-slate-200 rounded animate-pulse w-1/2 ${darkMode ? 'bg-slate-600' : 'bg-slate-200'}`}></div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : actionItems.length > 0 ? (
                    <div className="space-y-4">
                      {/* Action items are automatically prioritized: Slack messages mentioning the user appear first */}
                      {actionItems.map((item, index) => (
                        <div key={index} className="flex items-start gap-3">
                          <div className={`w-2 h-2 rounded-full mt-2 flex-shrink-0 ${getPriorityBulletColor(item.priority)}`}></div>
                          <div className="flex-1 min-w-0">
                            <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'} break-words`}>
                              {item.description}
                            </p>
                            <div className="flex items-center gap-2 mt-1 flex-wrap">
                              <span className={`text-xs font-bold uppercase ${getPriorityColor(item.priority)}`}>
                                {item.priority}
                              </span>
                              <span className="text-violet-500 text-xs font-medium">{item.source}</span>
                              <span className={`text-xs ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                                {item.timestamp}
                              </span>
                              {item.url && (
                                <a
                                  href={item.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-blue-500 hover:text-blue-400 text-xs underline"
                                  title={item.url}
                                >
                                  {getLinkDisplayName(item.url)}
                                </a>
                              )}
                              {item.source === 'Slack' && item.description.toLowerCase().includes('because you were mentioned on slack') && (
                                <button
                                  onClick={() => handleFixAction(item.description)}
                                  className="ml-auto px-2 py-1 text-xs font-medium bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white rounded-md transition-all shadow-sm hover:shadow-md"
                                >
                                  Fix
                                </button>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className={`text-center py-8 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                      <AlertTriangle className="w-8 h-8 mx-auto mb-2 opacity-50" />
                      <p>No urgent actions needed</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default DashboardPage
