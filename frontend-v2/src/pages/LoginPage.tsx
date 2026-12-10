import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sun, Moon, Eye, EyeOff } from 'lucide-react'
import brydgeLogo from '../assets/icons/brydge_logo.png'
import { useAuth } from '../contexts/AuthContext'
import { useDarkMode } from '../contexts/DarkModeContext'

function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const { login, isAuthenticated } = useAuth()
  const { darkMode, toggleDarkMode } = useDarkMode()

  useEffect(() => {
    document.title = 'Login - Brydge'
    
    // Redirect if already authenticated
    if (isAuthenticated) {
      navigate('/dashboard')
    }
  }, [isAuthenticated, navigate])

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    setError('')

    try {
      await login(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed. Please check your credentials.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className={`min-h-screen ${darkMode ? 'bg-slate-950' : 'bg-slate-50'}`}>
      {/* Top Bar */}
      <div className="absolute top-0 left-0 right-0 flex items-center justify-between">
        {/* Header - Logo and Name */}
        <button 
          onClick={() => navigate('/')}
          className="flex items-center gap-4 group cursor-pointer text-left"
          style={{ 
            padding: '1.25rem 2rem',
            paddingBottom: '2rem'
          }}
        >
          <div className="w-11 h-11 flex items-center justify-center">
            <img 
              src={brydgeLogo}
              alt="Brydge Logo"
              className="w-10 h-10 transition-transform group-hover:scale-110"
            />
          </div>
          <div>
            <h1 className={`text-xl font-bold transition-colors ${darkMode ? 'text-white group-hover:text-violet-400' : 'text-slate-900 group-hover:text-violet-600'}`}>
              Brydge
            </h1>
            <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
              AI Knowledge Hub
            </p>
          </div>
        </button>

        {/* Dark Mode Toggle */}
        <div 
          className="flex items-center gap-3"
          style={{ padding: '1.25rem 2rem', paddingBottom: '2rem' }}
        >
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
        </div>
      </div>

      {/* Main Content */}
      <div className="flex items-center justify-center min-h-screen" style={{ paddingTop: '6rem' }}>
        <div className="w-full max-w-md px-8">
          <div 
            className={`rounded-2xl border transition-all shadow-xl ${
              darkMode 
                ? 'bg-slate-900 border-slate-800' 
                : 'bg-white border-slate-200'
            }`}
            style={{ padding: '3rem' }}
          >
            {/* Welcome Message */}
            <div className="text-center" style={{ marginBottom: '2rem' }}>
              <h2 className={`text-3xl font-bold mb-6 leading-tight bg-clip-text text-transparent ${
                darkMode 
                  ? 'bg-gradient-to-r from-slate-200 via-slate-100 to-slate-500'
                  : 'bg-gradient-to-r from-violet-600 via-violet-400 to-purple-600'
              }`} style={{ marginBottom: '1.5rem' }}>
                Welcome Back
              </h2>
              <p className={`text-lg leading-relaxed ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
                Sign in to access your personalized AI knowledge hub.
              </p>
            </div>

            {/* Login Form */}
            <form onSubmit={handleLogin} className="space-y-4" style={{ marginBottom: '2rem' }}>
              {/* Error Message */}
              {error && (
                <div className={`p-3 rounded-lg text-sm ${
                  darkMode 
                    ? 'bg-red-900/20 border border-red-700 text-red-400' 
                    : 'bg-red-50 border border-red-200 text-red-600'
                }`}>
                  {error}
                </div>
              )}

              {/* Email Field */}
              <div>
                <label htmlFor="email" className={`block text-sm font-medium ${
                  darkMode ? 'text-slate-300' : 'text-slate-700'
                }`} style={{ marginBottom: '12px' }}>
                  Email Address
                </label>
                <input
                  type="email"
                  id="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className={`w-full rounded-xl border transition-all ${
                    darkMode
                      ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500 focus:ring-1 focus:ring-violet-500'
                      : 'bg-white border-slate-300 text-slate-900 placeholder-slate-500 focus:border-violet-500 focus:ring-1 focus:ring-violet-500'
                  }`}
                  style={{ padding: '16px 20px' }}
                  placeholder="Enter your email"
                />
              </div>

              {/* Password Field */}
              <div style={{ marginTop: '20px' }}>
                <label htmlFor="password" className={`block text-sm font-medium ${
                  darkMode ? 'text-slate-300' : 'text-slate-700'
                }`} style={{ marginBottom: '12px' }}>
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    id="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    className={`w-full rounded-xl border transition-all ${
                      darkMode
                        ? 'bg-slate-800 border-slate-700 text-white placeholder-slate-400 focus:border-violet-500 focus:ring-1 focus:ring-violet-500'
                        : 'bg-white border-slate-300 text-slate-900 placeholder-slate-500 focus:border-violet-500 focus:ring-1 focus:ring-violet-500'
                    }`}
                    style={{ padding: '16px 52px 16px 20px' }}
                    placeholder="Enter your password"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className={`absolute right-3 top-1/2 transform -translate-y-1/2 p-1 ${
                      showPassword 
                        ? 'text-violet-400 hover:text-violet-300' 
                        : darkMode 
                          ? 'text-slate-400 hover:text-slate-300' 
                          : 'text-slate-500 hover:text-slate-700'
                    }`}
                  >
                    {showPassword ? (
                      <Eye className="w-5 h-5" />
                    ) : (
                      <EyeOff className="w-5 h-5" />
                    )}
                  </button>
                </div>
              </div>

              {/* Login Button */}
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-gradient-to-r from-violet-500 to-purple-600 hover:from-violet-600 hover:to-purple-700 text-white font-semibold rounded-xl transition-all shadow-lg hover:shadow-xl transform hover:scale-[1.02] disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
                style={{ padding: '0.75rem 2rem', marginTop: '1rem' }}
              >
                {loading ? 'Signing In...' : 'Sign In'}
              </button>
            </form>

            {/* Footer */}
            <div className="text-center">
              <p className={`text-sm leading-relaxed ${darkMode ? 'text-slate-500' : 'text-slate-400'}`}>
                By signing in, you agree to our Terms of Service and Privacy Policy
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default LoginPage
