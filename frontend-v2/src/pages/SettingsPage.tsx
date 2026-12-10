import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { 
  Sun,
  Moon,
  User,
  LogOut,
  Settings,
  Menu,
  X,
  Home,
  Search,
  MessageSquare,
  Save,
  Eye,
  EyeOff,
  CheckCircle,
  AlertCircle,
  Loader2
} from 'lucide-react'
import brydgeLogo from '../assets/icons/brydge_logo.png'
import githubIcon from '../assets/icons/github.png'
import jiraIcon from '../assets/icons/jira.png'
import confluenceIcon from '../assets/icons/confluence.png'
import slackIcon from '../assets/icons/slack.png'
import { useAuth } from '../contexts/AuthContext'
import { useDarkMode } from '../contexts/DarkModeContext'
import { updateUserProfile, changePassword, getBrydges, type UserUpdateRequest, type PasswordChangeRequest } from '../lib/api'
import type { Brydge } from '../types/index'

const brydgeIcons: Record<string, string> = {
  github: githubIcon,
  jira: jiraIcon,
  confluence: confluenceIcon,
  slack: slackIcon,
}

// Helper function to get display name from full name
const getDisplayName = (fullName: string | null | undefined): string => {
  if (!fullName || fullName.trim() === '') return 'User'
  return fullName.trim()
}

function SettingsPage() {
  const navigate = useNavigate()
  const { logout, user } = useAuth()
  const { darkMode, toggleDarkMode } = useDarkMode()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [brydges, setBrydges] = useState<Brydge[]>([])
  
  // Form states
  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    email: user?.email || ''
  })
  
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  })
  
  const [showPasswords, setShowPasswords] = useState({
    current: false,
    new: false,
    confirm: false
  })
  
  // Loading and error states
  const [loading, setLoading] = useState(false)
  const [passwordLoading, setPasswordLoading] = useState(false)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [success, setSuccess] = useState<Record<string, string>>({})

  useEffect(() => {
    document.title = 'Settings - Brydge'
    loadBrydges()
    
    // Initialize form with current user data
    if (user) {
      setProfileForm({
        full_name: user.full_name || '',
        email: user.email || ''
      })
    }
  }, [user])

  const loadBrydges = async () => {
    try {
      const data = await getBrydges()
      setBrydges(data)
    } catch (error) {
      console.error('Failed to load brydges:', error)
    }
  }

  const handleProfileUpdate = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setErrors({})
    setSuccess({})
    
    try {
      const updates: UserUpdateRequest = {}
      
      if (profileForm.full_name !== user?.full_name) {
        updates.full_name = profileForm.full_name
      }
      
      if (profileForm.email !== user?.email) {
        updates.email = profileForm.email
      }
      
      if (Object.keys(updates).length === 0) {
        setErrors({ profile: 'No changes to save' })
        return
      }
      
      await updateUserProfile(updates)
      setSuccess({ profile: 'Profile updated successfully!' })
      
      // Clear form after successful update
      setTimeout(() => {
        setSuccess({})
      }, 3000)
      
    } catch (error: any) {
      console.error('Profile update failed:', error)
      setErrors({ 
        profile: error.response?.data?.detail || 'Failed to update profile. Please try again.' 
      })
    } finally {
      setLoading(false)
    }
  }

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault()
    setPasswordLoading(true)
    setErrors({})
    setSuccess({})
    
    // Validation
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setErrors({ password: 'New passwords do not match' })
      setPasswordLoading(false)
      return
    }
    
    if (passwordForm.new_password.length < 6) {
      setErrors({ password: 'New password must be at least 6 characters long' })
      setPasswordLoading(false)
      return
    }
    
    try {
      const passwordData: PasswordChangeRequest = {
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password
      }
      
      await changePassword(passwordData)
      setSuccess({ password: 'Password changed successfully!' })
      
      // Clear password form
      setPasswordForm({
        current_password: '',
        new_password: '',
        confirm_password: ''
      })
      
      // Clear success message after 3 seconds
      setTimeout(() => {
        setSuccess({})
      }, 3000)
      
    } catch (error: any) {
      console.error('Password change failed:', error)
      setErrors({ 
        password: error.response?.data?.detail || 'Failed to change password. Please try again.' 
      })
    } finally {
      setPasswordLoading(false)
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  const togglePasswordVisibility = (field: 'current' | 'new' | 'confirm') => {
    setShowPasswords(prev => ({
      ...prev,
      [field]: !prev[field]
    }))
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
                Settings
              </h2>
              <p className={`text-lg ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                Manage your account settings and preferences
              </p>
            </div>

            <div className="space-y-8">
              {/* User Settings Section */}
              <div>
                <h3 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`} style={{ marginBottom: '1.5rem' }}>
                  User Settings
                </h3>
                
                <div className={`rounded-2xl transition-all ${
                  darkMode ? 'bg-slate-900' : 'bg-white shadow-sm'
                }`} style={{ padding: '2rem' }}>
                  
                  {/* Profile Update Form */}
                  <form onSubmit={handleProfileUpdate} className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div>
                        <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                          Full Name
                        </label>
                        <input
                          type="text"
                          value={profileForm.full_name}
                          onChange={(e) => setProfileForm(prev => ({ ...prev, full_name: e.target.value }))}
                          className={`w-full px-4 py-3 rounded-xl border transition-colors ${
                            darkMode 
                              ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500' 
                              : 'bg-white border-slate-200 text-slate-900 placeholder-slate-500 focus:border-violet-500'
                          }`}
                          placeholder="Enter your full name"
                        />
                      </div>
                      
                      <div>
                        <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                          Email Address
                        </label>
                        <input
                          type="email"
                          value={profileForm.email}
                          onChange={(e) => setProfileForm(prev => ({ ...prev, email: e.target.value }))}
                          className={`w-full px-4 py-3 rounded-xl border transition-colors ${
                            darkMode 
                              ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500' 
                              : 'bg-white border-slate-200 text-slate-900 placeholder-slate-500 focus:border-violet-500'
                          }`}
                          placeholder="Enter your email"
                        />
                      </div>
                    </div>
                    
                    {/* Error/Success Messages */}
                    {errors.profile && (
                      <div className={`p-3 rounded-lg flex items-center gap-2 ${
                        darkMode ? 'bg-red-900/20 border border-red-700' : 'bg-red-50 border border-red-200'
                      }`}>
                        <AlertCircle className="w-4 h-4 text-red-400" />
                        <span className={`text-sm ${darkMode ? 'text-red-400' : 'text-red-600'}`}>
                          {errors.profile}
                        </span>
                      </div>
                    )}
                    
                    {success.profile && (
                      <div className={`p-3 rounded-lg flex items-center gap-2 ${
                        darkMode ? 'bg-emerald-900/20 border border-emerald-700' : 'bg-emerald-50 border border-emerald-200'
                      }`}>
                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                        <span className={`text-sm ${darkMode ? 'text-emerald-400' : 'text-emerald-600'}`}>
                          {success.profile}
                        </span>
                      </div>
                    )}
                    
                    <button
                      type="submit"
                      disabled={loading}
                      className="flex items-center gap-3 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                      style={{ padding: '1rem 2rem' }}
                    >
                      {loading ? (
                        <Loader2 className="w-5 h-5 animate-spin" />
                      ) : (
                        <Save className="w-5 h-5" />
                      )}
                      Save Profile Changes
                    </button>
                  </form>
                </div>
              </div>

              {/* Password Change Section */}
              <div>
                <h3 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`} style={{ marginBottom: '1.5rem' }}>
                  Change Password
                </h3>
                
                <div className={`rounded-2xl transition-all ${
                  darkMode ? 'bg-slate-900' : 'bg-white shadow-sm'
                }`} style={{ padding: '2rem' }}>
                  
                  <form onSubmit={handlePasswordChange} className="space-y-6">
                    <div className="space-y-4">
                      <div>
                        <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                          Current Password
                        </label>
                        <div className="relative">
                          <input
                            type={showPasswords.current ? 'text' : 'password'}
                            value={passwordForm.current_password}
                            onChange={(e) => setPasswordForm(prev => ({ ...prev, current_password: e.target.value }))}
                            className={`w-full px-4 py-3 pr-12 rounded-xl border transition-colors ${
                              darkMode 
                                ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500' 
                                : 'bg-white border-slate-200 text-slate-900 placeholder-slate-500 focus:border-violet-500'
                            }`}
                            placeholder="Enter current password"
                            required
                          />
                          <button
                            type="button"
                            onClick={() => togglePasswordVisibility('current')}
                            className="absolute right-3 top-1/2 transform -translate-y-1/2"
                          >
                            {showPasswords.current ? (
                              <EyeOff className={`w-5 h-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'}`} />
                            ) : (
                              <Eye className={`w-5 h-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'}`} />
                            )}
                          </button>
                        </div>
                      </div>
                      
                      <div>
                        <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                          New Password
                        </label>
                        <div className="relative">
                          <input
                            type={showPasswords.new ? 'text' : 'password'}
                            value={passwordForm.new_password}
                            onChange={(e) => setPasswordForm(prev => ({ ...prev, new_password: e.target.value }))}
                            className={`w-full px-4 py-3 pr-12 rounded-xl border transition-colors ${
                              darkMode 
                                ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500' 
                                : 'bg-white border-slate-200 text-slate-900 placeholder-slate-500 focus:border-violet-500'
                            }`}
                            placeholder="Enter new password"
                            required
                          />
                          <button
                            type="button"
                            onClick={() => togglePasswordVisibility('new')}
                            className="absolute right-3 top-1/2 transform -translate-y-1/2"
                          >
                            {showPasswords.new ? (
                              <EyeOff className={`w-5 h-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'}`} />
                            ) : (
                              <Eye className={`w-5 h-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'}`} />
                            )}
                          </button>
                        </div>
                      </div>
                      
                      <div>
                        <label className={`block text-sm font-medium mb-2 ${darkMode ? 'text-slate-300' : 'text-slate-700'}`}>
                          Confirm New Password
                        </label>
                        <div className="relative">
                          <input
                            type={showPasswords.confirm ? 'text' : 'password'}
                            value={passwordForm.confirm_password}
                            onChange={(e) => setPasswordForm(prev => ({ ...prev, confirm_password: e.target.value }))}
                            className={`w-full px-4 py-3 pr-12 rounded-xl border transition-colors ${
                              darkMode 
                                ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500' 
                                : 'bg-white border-slate-200 text-slate-900 placeholder-slate-500 focus:border-violet-500'
                            }`}
                            placeholder="Confirm new password"
                            required
                          />
                          <button
                            type="button"
                            onClick={() => togglePasswordVisibility('confirm')}
                            className="absolute right-3 top-1/2 transform -translate-y-1/2"
                          >
                            {showPasswords.confirm ? (
                              <EyeOff className={`w-5 h-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'}`} />
                            ) : (
                              <Eye className={`w-5 h-5 ${darkMode ? 'text-slate-400' : 'text-slate-500'}`} />
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                    
                    {/* Error/Success Messages */}
                    {errors.password && (
                      <div className={`p-3 rounded-lg flex items-center gap-2 ${
                        darkMode ? 'bg-red-900/20 border border-red-700' : 'bg-red-50 border border-red-200'
                      }`}>
                        <AlertCircle className="w-4 h-4 text-red-400" />
                        <span className={`text-sm ${darkMode ? 'text-red-400' : 'text-red-600'}`}>
                          {errors.password}
                        </span>
                      </div>
                    )}
                    
                    {success.password && (
                      <div className={`p-3 rounded-lg flex items-center gap-2 ${
                        darkMode ? 'bg-emerald-900/20 border border-emerald-700' : 'bg-emerald-50 border border-emerald-200'
                      }`}>
                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                        <span className={`text-sm ${darkMode ? 'text-emerald-400' : 'text-emerald-600'}`}>
                          {success.password}
                        </span>
                      </div>
                    )}
                    
                    <button
                      type="submit"
                      disabled={passwordLoading}
                      className="flex items-center gap-3 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg disabled:opacity-50 disabled:cursor-not-allowed"
                      style={{ padding: '1rem 2rem' }}
                    >
                      {passwordLoading ? (
                        <Loader2 className="w-5 h-5 animate-spin" />
                      ) : (
                        <Save className="w-5 h-5" />
                      )}
                      Change Password
                    </button>
                  </form>
                </div>
              </div>

              {/* Brydges Section */}
              <div>
                <h3 className={`text-xl font-semibold ${darkMode ? 'text-white' : 'text-slate-900'}`} style={{ marginBottom: '1.5rem' }}>
                  Brydges
                </h3>
                
                <div className={`rounded-2xl transition-all ${
                  darkMode ? 'bg-slate-900' : 'bg-white shadow-sm'
                }`} style={{ padding: '2rem' }}>
                  <div className="flex items-center justify-between">
                    <div>
                      <h4 className={`text-lg font-medium ${darkMode ? 'text-white' : 'text-slate-900'}`} style={{ marginBottom: '0.5rem' }}>
                        Manage Your Integrations
                      </h4>
                      <p className={`text-sm ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                        Connect and manage your GitHub, Jira, Confluence, and Slack integrations
                      </p>
                    </div>
                    
                    <button
                      onClick={() => navigate('/brydges')}
                      className="flex items-center gap-3 rounded-xl bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-medium transition-all shadow-lg"
                      style={{ padding: '1rem 2rem' }}
                    >
                      <Settings className="w-5 h-5" />
                      Manage Brydges
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default SettingsPage
