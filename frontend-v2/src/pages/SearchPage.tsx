import { useState, useEffect, useCallback, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { 
  Loader2, 
  Sparkles, 
  MessageSquare, 
  Sun, 
  Moon, 
  Clock, 
  Plus, 
  User, 
  LogOut, 
  Settings, 
  Menu, 
  X, 
  Search, 
  Home,
  ChevronDown,
  ChevronUp,
  Filter,
  ExternalLink,
  ArrowRight
} from 'lucide-react'
import { searchResults as searchResultsAPI, generateAIOverview, getBrydges } from '../lib/api'
import type { Source } from '../types/index'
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

interface SearchResult {
  id: string
  title: string
  content: string
  source: string
  url: string
  metadata?: Record<string, any>
}

interface AIOverview {
  summary: string
  generated: boolean
}

function SearchPage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { logout, user } = useAuth()
  const { darkMode, toggleDarkMode } = useDarkMode()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [searchInput, setSearchInput] = useState('')
  const [searchResults, setSearchResults] = useState<SearchResult[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [activeBrydgesCount, setActiveBrydgesCount] = useState(0)
  const [brydges, setBrydges] = useState<any[]>([])
  const [showRecentSearchesDropdown, setShowRecentSearchesDropdown] = useState(false)
  const [recentSearchesTimeout, setRecentSearchesTimeout] = useState<number | null>(null)
  const [hasSearched, setHasSearched] = useState(false)
  const [aiOverview, setAiOverview] = useState<AIOverview>({ summary: '', generated: false })
  const [showAiOverview, setShowAiOverview] = useState(false)
  const [showFilters, setShowFilters] = useState(false)
  const [selectedBrydges, setSelectedBrydges] = useState<string[]>([])
  const [displayedResults, setDisplayedResults] = useState(20)
  const [recentSearches, setRecentSearches] = useState<Array<{id: number, query: string}>>([])
  const hasInitialized = useRef(false)
  const [placeholderText, setPlaceholderText] = useState('')
  const [isDeleting, setIsDeleting] = useState(false)
  const [loopIndex, setLoopIndex] = useState(0)
  const [showCursor, setShowCursor] = useState(true)

  const brydgeIcons: Record<string, string> = {
    github: githubIcon,
    jira: jiraIcon,
    confluence: confluenceIcon,
    slack: slackIcon,
  }

  const handleSearch = useCallback(async (query: string) => {
    if (!query.trim() || isLoading) return

    setIsLoading(true)
    setHasSearched(true)
    setDisplayedResults(20)

    // Update URL parameters
    const newSearchParams = new URLSearchParams()
    newSearchParams.set('q', query)
    if (selectedBrydges.length > 0) {
      newSearchParams.set('filters', selectedBrydges.join(','))
    }
    setSearchParams(newSearchParams)

    try {
      // Use new search API that returns just results without LLM answer
      // Don't filter by brydges in API call - we'll filter on frontend
      const response = await searchResultsAPI(query, 20)
      
      // Convert sources to search results format
      const results: SearchResult[] = response.results.map((source: Source, index: number) => ({
        id: `${index}`,
        title: source.title,
        content: source.content,
        source: source.source,
        url: source.url,
        metadata: source.metadata
      }))
      
      setSearchResults(results)
      
      // Generate AI overview
      await generateAIOverviewLocal(results, query)
      
      // Add to recent searches
      const newSearch = {
        id: Date.now(),
        query: query
      }
      setRecentSearches(prev => [newSearch, ...prev.slice(0, 9)]) // Keep last 10
      
    } catch (error) {
      console.error('Search error:', error)
    } finally {
      setIsLoading(false)
    }
  }, [isLoading, selectedBrydges, setSearchParams])

  const generateAIOverviewLocal = async (results: SearchResult[], query: string) => {
    try {
      // Call new AI overview API
      const response = await generateAIOverview(query, results)
      setAiOverview({ summary: response.overview, generated: true })
    } catch (error) {
      console.error('AI Overview generation error:', error)
      // Fallback to simple summary
      const summary = `Based on your search for "${query}", I found ${results.length} relevant documents across your connected tools. The results include information from ${[...new Set(results.map(r => r.source))].join(', ')}.`
      setAiOverview({ summary, generated: true })
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    handleSearch(searchInput)
  }

  const handleContinueInChat = () => {
    const message = `Please Elaborate {User Query: ${searchInput}, AI Search Overview: ${aiOverview.summary}}`
    navigate(`/chat?q=${encodeURIComponent(message)}`)
  }

  const handleShowMore = () => {
    setDisplayedResults(prev => Math.min(prev + 10, 50))
  }

  const handleBrydgeFilterChange = (brydgeType: string, checked: boolean) => {
    let newFilters: string[]
    if (checked) {
      newFilters = [...selectedBrydges, brydgeType]
    } else {
      newFilters = selectedBrydges.filter(type => type !== brydgeType)
    }
    setSelectedBrydges(newFilters)
    
    // Update URL parameters
    const newSearchParams = new URLSearchParams(searchParams)
    if (newFilters.length > 0) {
      newSearchParams.set('filters', newFilters.join(','))
    } else {
      newSearchParams.delete('filters')
    }
    setSearchParams(newSearchParams)
  }

  // Note: Filter changes are handled by the frontend filtering, not by re-searching

  // Handle initial page load and restore state from URL parameters
  useEffect(() => {
    if (hasInitialized.current) return
    
    const query = searchParams.get('q')
    const filters = searchParams.get('filters')
    
    if (query) {
      setSearchInput(query)
      setHasSearched(true)
      
      // Set filters if they exist in URL
      if (filters) {
        const filterArray = filters.split(',').filter(f => f.trim())
        setSelectedBrydges(filterArray)
      }
      
      // Auto-search if we have a query
      handleSearch(query)
    }
    
    hasInitialized.current = true
  }, [searchParams, handleSearch])

  // Load recent searches from localStorage on mount
  useEffect(() => {
    const savedSearches = localStorage.getItem('recentSearches')
    if (savedSearches) {
      try {
        const parsed = JSON.parse(savedSearches)
        setRecentSearches(parsed)
      } catch (error) {
        console.error('Error parsing recent searches:', error)
      }
    }
  }, [])

  // Save recent searches to localStorage whenever they change
  useEffect(() => {
    if (recentSearches.length > 0) {
      localStorage.setItem('recentSearches', JSON.stringify(recentSearches))
    }
  }, [recentSearches])

  // Fetch Brydge count on component mount
  useEffect(() => {
    const fetchBrydgeCount = async () => {
      try {
        const brydgesData = await getBrydges()
        setBrydges(brydgesData)
        const activeCount = brydgesData.filter((brydge: any) => brydge.is_active).length
        setActiveBrydgesCount(activeCount)
        
        // Set default selected brydges to all active ones
        const activeBrydgeTypes = brydgesData
          .filter((brydge: any) => brydge.is_active)
          .map((brydge: any) => brydge.brydge_type)
        setSelectedBrydges(activeBrydgeTypes)
      } catch (error) {
        console.error('Error fetching brydge count:', error)
      }
    }

    fetchBrydgeCount()
    document.title = 'Brydge Search'
  }, [])

  // Cleanup timeout on unmount
  useEffect(() => {
    return () => {
      if (recentSearchesTimeout) {
        clearTimeout(recentSearchesTimeout)
      }
    }
  }, [recentSearchesTimeout])

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  // Filter results based on selected brydges
  const filteredResults = searchResults.filter(result => 
    selectedBrydges.length > 0 && selectedBrydges.includes(result.source.toLowerCase())
  )


  const typingTexts = [
    "engineering knowledge...",
    "Github repos...",
    "Jira tickets...",
    "Confluence docs...",
    "Slack messages..."
  ]

  // Typing animation effect
  useEffect(() => {
    const staticPart = "Search for anything about your "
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
              <div className="grid gap-3" style={{ gridTemplateColumns: '1.4fr 1fr' }}>
                <button 
                  onClick={() => {
                    setSearchInput('')
                    setSearchResults([])
                    setHasSearched(false)
                    setAiOverview({ summary: '', generated: false })
                    setSearchParams({}) // Clear URL parameters
                  }}
                  style={{ padding: '0.875rem 0.5rem' }}
                  className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
                >
                  <Plus className="w-4 h-4" />
                  New Search
                </button>
                <button 
                  onClick={() => navigate('/chat')}
                  style={{ padding: '0.875rem 1.5rem' }}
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
                  Recent Searches
                </h3>
              </div>
              
              <div className="space-y-3">
                {recentSearches.map((search) => (
                  <button
                    key={search.id}
                    onClick={() => {
                      setSearchInput(search.query)
                      handleSearch(search.query)
                    }}
                    style={{ padding: '1rem' }}
                    className={`w-full text-left rounded-xl transition-all group ${
                      darkMode 
                        ? 'hover:bg-slate-800 border border-transparent hover:border-slate-700' 
                        : 'hover:bg-slate-100 border border-transparent hover:border-slate-200'
                    }`}
                  >
                    <div className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                      {search.query}
                    </div>
                  </button>
                ))}
                {recentSearches.length === 0 && (
                  <div className={`text-sm ${darkMode ? 'text-slate-500' : 'text-slate-400'} text-center py-4`}>
                    No recent searches
                  </div>
                )}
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
                onClick={() => {
                  setSearchInput('')
                  setSearchResults([])
                  setHasSearched(false)
                  setAiOverview({ summary: '', generated: false })
                  setSearchParams({}) // Clear URL parameters
                }}
                style={{ padding: '0.9rem' }}
                className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
              >
                <Plus size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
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
                onMouseEnter={() => {
                  if (recentSearchesTimeout) {
                    clearTimeout(recentSearchesTimeout)
                    setRecentSearchesTimeout(null)
                  }
                  setShowRecentSearchesDropdown(true)
                }}
                onMouseLeave={() => {
                  const timeout = setTimeout(() => {
                    setShowRecentSearchesDropdown(false)
                  }, 150) // Small delay to allow moving mouse to dropdown
                  setRecentSearchesTimeout(timeout)
                }}
              >
                <button
                  onClick={() => setSidebarOpen(true)}
                  style={{ padding: '0.9rem' }}
                  className={`group rounded-xl transition-colors ${darkMode ? 'hover:bg-slate-800' : 'hover:bg-slate-100'}`}
                >
                  <Clock size={18} className={`transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-500 group-hover:text-violet-500'}`} />
                </button>
                
                {showRecentSearchesDropdown && (
                  <div 
                    className={`absolute left-full top-0 w-64 rounded-xl shadow-xl z-50 ${
                      darkMode ? 'bg-slate-900/90' : 'bg-white/90'
                    } backdrop-blur-md`}
                    style={{ padding: '1rem', marginLeft: '0.5rem' }}
                  >
                    <div className="space-y-3">
                      {recentSearches.slice(0, 5).map((search) => (
                        <button
                          key={search.id}
                          onClick={() => {
                            setSearchInput(search.query)
                            handleSearch(search.query)
                          }}
                          style={{ padding: '1rem' }}
                          className={`w-full text-left rounded-xl transition-all group ${
                            darkMode 
                              ? 'hover:bg-slate-800' 
                              : 'hover:bg-slate-100'
                          }`}
                        >
                          <div className={`text-sm font-medium line-clamp-2 ${darkMode ? 'text-white' : 'text-slate-900'} group-hover:text-violet-400 transition-colors`}>
                            {search.query}
                          </div>
                        </button>
                      ))}
                      {recentSearches.length === 0 && (
                        <div className={`text-sm ${darkMode ? 'text-slate-500' : 'text-slate-400'} text-center py-4`}>
                          No recent searches
                        </div>
                      )}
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
              <h1 className={`text-xl font-bold transition-colors ${darkMode ? 'text-white group-hover:text-violet-400' : 'text-slate-900 group-hover:text-violet-600'}`}>Brydge Search</h1>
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

        {/* Search Area */}
        <div className={`flex-1 overflow-y-auto flex justify-center ${!hasSearched ? 'items-center' : 'items-start'}`} style={{ paddingTop: hasSearched ? '5rem' : '0', paddingBottom: hasSearched ? '2rem' : '0' }}>
          <div className="max-w-4xl px-8 w-full">
            {!hasSearched ? (
              <div className="flex flex-col items-center justify-center text-center py-12">
                <div className="mb-12">
                  <div className="w-24 h-24 rounded-3xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center shadow-2xl mx-auto">
                    <Search className="w-12 h-12 text-white" />
                  </div>
                </div>

                <h2 className={`text-5xl md:text-6xl font-bold mb-6 leading-tight bg-clip-text text-transparent ${
                  darkMode 
                    ? 'bg-gradient-to-r from-slate-200 via-slate-100 to-slate-500'
                    : 'bg-gradient-to-r from-violet-600 via-violet-400 to-purple-600'
                }`}>
                  Search for anything.
                </h2>
                
                <p style={{ paddingTop: '0.5rem', paddingBottom: '1.5rem' }} className={`text-lg mb-16 max-w-2xl leading-relaxed ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                  Find information across your GitHub repos, Jira tickets, Confluence docs, and Slack messages—all in one place
                </p>

                <div className="w-full max-w-3xl">
                  <form onSubmit={handleSubmit} className="relative">
                    <input
                      type="text"
                      value={searchInput}
                      onChange={(e) => setSearchInput(e.target.value)}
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
                      disabled={isLoading || !searchInput.trim()}
                      style={{ padding: '0.875rem' }}
                      className="absolute right-3 top-1/2 -translate-y-1/2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <Search className="w-5 h-5 text-white" />
                    </button>
                  </form>
                </div>
              </div>
            ) : (
              <div className="space-y-8 py-8">
                {/* Search Bar at Top */}
                <div className="w-full">
                  <form onSubmit={handleSubmit} className="relative">
                    <input
                      type="text"
                      value={searchInput}
                      onChange={(e) => setSearchInput(e.target.value)}
                      placeholder="Search across your knowledge base..."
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
                      disabled={isLoading || !searchInput.trim()}
                      style={{ padding: '0.875rem' }}
                      className="absolute right-3 top-1/2 -translate-y-1/2 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <Search className="w-5 h-5 text-white" />
                    </button>
                  </form>
                </div>

                {/* Search Results Header */}
                <div className="flex items-center justify-between">
                  <h3 className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                    Search Results
                  </h3>
                  <div className="flex items-center gap-4">
                    {/* AI Overview Dropdown */}
                    <div className="relative">
                      <button
                        onClick={() => {
                          setShowAiOverview(!showAiOverview)
                          if (!showAiOverview) setShowFilters(false) // Collapse filters when opening AI overview
                        }}
                        className={`flex items-center gap-2 px-4 py-2 rounded-xl border transition-all ${
                          showAiOverview
                            ? darkMode 
                              ? 'border-violet-500 bg-violet-500/10 text-violet-400' 
                              : 'border-violet-400 bg-violet-400/10 text-violet-500'
                            : darkMode 
                              ? 'border-slate-700 hover:bg-slate-800 text-slate-300 hover:text-violet-400' 
                              : 'border-slate-200 hover:bg-slate-100 text-slate-600 hover:text-violet-500'
                        }`}
                      >
                        <Sparkles className={`w-4 h-4 ${showAiOverview ? (darkMode ? 'text-violet-400' : 'text-violet-500') : ''}`} />
                        AI Overview
                        {showAiOverview ? <ChevronUp className={`w-4 h-4 ${darkMode ? 'text-violet-400' : 'text-violet-500'}`} /> : <ChevronDown className="w-4 h-4" />}
                      </button>
                      
                      {showAiOverview && (
                        <div 
                          className={`absolute top-full left-0 mt-2 w-96 rounded-xl shadow-xl z-50 ${
                            darkMode ? 'bg-slate-900/90' : 'bg-white/90'
                          } backdrop-blur-md`}
                          style={{ padding: '1.5rem' }}
                        >
                          <div className={`text-sm leading-relaxed mb-4 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                            {aiOverview.generated ? aiOverview.summary : 'Generating overview...'}
                          </div>
                          <button
                            onClick={handleContinueInChat}
                            className={`w-full flex items-center justify-center gap-3 rounded-xl font-medium transition-all ${
                              darkMode 
                                ? 'bg-white/10 hover:bg-white/20 text-slate-300 hover:text-violet-400' 
                                : 'bg-black/10 hover:bg-black/20 text-slate-600 hover:text-violet-600'
                            }`}
                            style={{ padding: '0.875rem 1.25rem' }}
                          >
                            <ArrowRight className="w-4 h-4" />
                            Continue in Chat
                          </button>
                        </div>
                      )}
                    </div>

                    {/* Filters Dropdown */}
                    <div className="relative">
                      <button
                        onClick={() => {
                          setShowFilters(!showFilters)
                          if (!showFilters) setShowAiOverview(false) // Collapse AI overview when opening filters
                        }}
                        className={`flex items-center gap-2 px-4 py-2 rounded-xl border transition-all ${
                          showFilters
                            ? darkMode 
                              ? 'border-violet-500 bg-violet-500/10 text-violet-400' 
                              : 'border-violet-400 bg-violet-400/10 text-violet-500'
                            : darkMode 
                              ? 'border-slate-700 hover:bg-slate-800 text-slate-300 hover:text-violet-400' 
                              : 'border-slate-200 hover:bg-slate-100 text-slate-600 hover:text-violet-500'
                        }`}
                      >
                        <Filter className={`w-4 h-4 ${showFilters ? (darkMode ? 'text-violet-400' : 'text-violet-500') : ''}`} />
                        Filters
                        {showFilters ? <ChevronUp className={`w-4 h-4 ${darkMode ? 'text-violet-400' : 'text-violet-500'}`} /> : <ChevronDown className="w-4 h-4" />}
                      </button>
                      
                      {showFilters && (
                        <div 
                          className={`absolute top-full right-0 mt-2 w-64 rounded-xl shadow-xl z-50 ${
                            darkMode ? 'bg-slate-900/90' : 'bg-white/90'
                          } backdrop-blur-md`}
                          style={{ padding: '1.5rem' }}
                        >
                          <h4 className={`text-sm font-semibold mb-3 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                            Filter by Source
                          </h4>
                          <div className="space-y-2">
                            {['github', 'jira', 'confluence', 'slack'].map(type => {
                              const isActive = brydges.some(b => b.brydge_type === type && b.is_active)
                              const isSelected = selectedBrydges.includes(type)
                              
                              if (!isActive) return null
                              
                              return (
                                <label key={type} className="flex items-center gap-3 cursor-pointer">
                                  <input
                                    type="checkbox"
                                    checked={isSelected}
                                    onChange={(e) => handleBrydgeFilterChange(type, e.target.checked)}
                                    className="w-4 h-4 rounded border-2 border-slate-300 text-violet-600 focus:ring-violet-500"
                                  />
                                  <div className="flex items-center gap-2">
                                    <img 
                                      src={brydgeIcons[type]} 
                                      alt={type}
                                      className={`w-4 h-4 ${type === 'github' && darkMode ? 'invert' : ''}`}
                                    />
                                    <span className={`text-sm capitalize ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                                      {type}
                                    </span>
                                  </div>
                                </label>
                              )
                            })}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>

                {/* Loading State */}
                {isLoading && (
                  <div className={`flex items-center gap-3 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    <span>Searching knowledge base...</span>
                  </div>
                )}

                {/* Search Results */}
                {!isLoading && filteredResults.length > 0 && (
                  <div className="space-y-4">
                    {filteredResults.slice(0, displayedResults).map((result) => (
                      <a
                        key={result.id}
                        href={result.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className={`group flex items-start gap-4 border rounded-xl transition-all ${
                          darkMode
                            ? 'bg-slate-800/50 border-slate-700 hover:border-blue-600 hover:bg-slate-800/80'
                            : 'bg-white/50 border-slate-200 hover:border-blue-400 hover:bg-white/80 shadow-sm'
                        }`}
                        style={{ padding: '1.5rem' }}
                      >
                        {/* Source Icon */}
                        <div className="w-12 h-12 rounded-lg flex items-center justify-center flex-shrink-0">
                          <img 
                            src={brydgeIcons[result.source.toLowerCase()] || githubIcon} 
                            alt={result.source}
                            className={`w-6 h-6 ${
                              result.source.toLowerCase() === 'github' && darkMode ? 'invert' : ''
                            }`}
                          />
                        </div>

                        {/* Content */}
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-2">
                            <h4 className={`text-lg font-semibold line-clamp-1 group-hover:text-violet-400 transition-colors ${
                              darkMode ? 'text-white' : 'text-slate-900'
                            }`}>
                              {result.title}
                            </h4>
                            <ExternalLink className={`w-4 h-4 flex-shrink-0 transition-colors ${
                              darkMode 
                                ? 'text-slate-500 group-hover:text-violet-400' 
                                : 'text-slate-400 group-hover:text-violet-600'
                            }`} />
                          </div>
                          <p className={`text-sm line-clamp-2 mb-2 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                            {result.content}
                          </p>
                          <div className="flex items-center gap-2">
                            <span className={`text-xs font-medium uppercase ${darkMode ? 'text-blue-400' : 'text-blue-600'}`}>
                              {result.source}
                            </span>
                          </div>
                        </div>
                      </a>
                    ))}

                    {/* Show More Button */}
                    {filteredResults.length > displayedResults && displayedResults < 50 && (
                      <div className="flex justify-center pt-8">
                        <button
                          onClick={handleShowMore}
                          className="px-6 py-3 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
                        >
                          Show More ({Math.min(10, filteredResults.length - displayedResults)} more)
                        </button>
                      </div>
                    )}
                  </div>
                )}

                {/* No Results */}
                {!isLoading && filteredResults.length === 0 && searchResults.length > 0 && (
                  <div className={`text-center py-12 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                    <Filter className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p className="text-lg">No results match your current filters</p>
                    <p className="text-sm">Try adjusting your filter settings</p>
                  </div>
                )}

                {/* No Results at All */}
                {!isLoading && searchResults.length === 0 && (
                  <div className={`text-center py-12 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                    <Search className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p className="text-lg">No results found</p>
                    {activeBrydgesCount === 0 ? (
                      <p className="text-sm">Connect some Brydges to start searching your knowledge base</p>
                    ) : (
                      <p className="text-sm">Try a different search term</p>
                    )}
                  </div>
                )}

                {/* No Results After Filtering */}
                {!isLoading && searchResults.length > 0 && filteredResults.length === 0 && (
                  <div className={`text-center py-12 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                    <Search className="w-12 h-12 mx-auto mb-4 opacity-50" />
                    <p className="text-lg">No results found for selected filters</p>
                    <p className="text-sm">Try adjusting your filters or search term</p>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default SearchPage
