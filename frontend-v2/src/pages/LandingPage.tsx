import { useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Sun,
  Moon,
  ArrowRight,
  Sparkles,
  Search,
  Zap,
  Shield,
  Github,
  MessageSquare,
  FileText,
  CheckCircle,
  ChevronRight,
} from 'lucide-react'
import brydgeLogo from '../assets/icons/brydge_logo.png'
import githubIcon from '../assets/icons/github.png'
import jiraIcon from '../assets/icons/jira.png'
import confluenceIcon from '../assets/icons/confluence.png'
import slackIcon from '../assets/icons/slack.png'
import { useDarkMode } from '../contexts/DarkModeContext'

function LandingPage() {
  const navigate = useNavigate()
  const { darkMode, toggleDarkMode } = useDarkMode()
  const shimmerStyleInjectedRef = useRef(false)

  useEffect(() => {
    document.title = 'Brydge - AI Knowledge Hub'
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

  const handleLogin = () => {
    navigate('/login')
  }

  const integrations = [
    { name: 'GitHub', iconSrc: githubIcon, color: 'from-gray-600 to-gray-800', invertInDark: true },
    { name: 'Jira', iconSrc: jiraIcon, color: 'from-blue-500 to-blue-700' },
    { name: 'Confluence', iconSrc: confluenceIcon, color: 'from-blue-600 to-blue-800' },
    { name: 'Slack', iconSrc: slackIcon, color: 'from-purple-500 to-purple-700' },
  ]

  const features = [
    {
      icon: Search,
      title: 'Unified Search',
      description:
        'Search across all your tools in one place. No more switching between tabs or apps.',
    },
    {
      icon: Zap,
      title: 'AI-Powered Insights',
      description:
        'Get intelligent answers powered by GenAI. Ask questions in natural language.',
    },
    {
      icon: Shield,
      title: 'Secure & Private',
      description:
        'Your data stays yours. Enterprise-grade security with end-to-end encryption.',
    },
  ]

  const useCases = [
    {
      title: 'Onboard New Engineers',
      description:
        'Cut onboarding time by 50% with instant access to all documentation and code history.',
    },
    {
      title: 'Resolve Incidents Faster',
      description:
        'Find relevant runbooks, past incidents, and code changes in seconds during outages.',
    },
    {
      title: 'Answer Customer Questions',
      description:
        'Quickly locate relevant documentation, tickets, and discussions to support customers.',
    },
  ]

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
      {/* Navigation */}
      <nav
        className={`fixed top-0 left-0 right-0 z-50 backdrop-blur-xl transition-all ${
          darkMode ? 'bg-slate-950/60' : 'bg-white/60'
        }`}
        style={{ WebkitMaskImage: 'linear-gradient(to bottom, black 65%, transparent 100%)', maskImage: 'linear-gradient(to bottom, black 65%, transparent 100%)' }}
      >
        <div className="max-w-6xl mx-auto px-4 sm:px-6 pt-3 pb-12" style={{ position: 'relative' }}>
          <div className="flex items-center justify-between">
            {/* Logo */}
            <button 
              onClick={() => navigate('/')}
              className="flex items-center gap-3 group cursor-pointer text-left"
            >
              <div className="relative">
            <img 
              src={brydgeLogo}
                  alt="Brydge"
                  className="w-9 h-9 transition-transform group-hover:scale-110"
            />
                <div className="absolute inset-0 bg-violet-500 rounded-lg blur-xl opacity-0 group-hover:opacity-30 transition-opacity"></div>
          </div>
          <div>
                <h1
                  className={`text-lg font-bold transition-colors ${
                    darkMode ? 'text-white group-hover:text-violet-400' : 'text-slate-900 group-hover:text-violet-600'
                  }`}
                >
              Brydge
                </h1>
                <p className={`text-xs ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>AI Knowledge Hub</p>
              </div>
            </button>

            {/* Right Actions */}
            <div className="flex items-center gap-3">
              <button
                onClick={toggleDarkMode}
                className={`p-2 rounded-lg transition-all relative overflow-hidden group ${
                  darkMode ? 'hover:bg-slate-800 text-slate-400' : 'hover:bg-slate-100 text-slate-600'
                }`}
              >
                <div className="absolute inset-0 bg-gradient-to-r from-violet-500/0 via-violet-500/10 to-violet-500/0 translate-x-[-100%] group-hover:translate-x-[100%] transition-transform duration-700"></div>
                {darkMode ? (
                  <Sun className="w-5 h-5 relative z-10 group-hover:text-yellow-400 transition-colors" />
                ) : (
                  <Moon className="w-5 h-5 relative z-10 group-hover:text-slate-900 transition-colors" />
                )}
              </button>
              <button
                onClick={handleLogin}
                className="relative px-6 py-2 rounded-lg font-medium transition-all text-white shadow-lg hover:shadow-xl overflow-hidden group"
              >
                <div className="absolute inset-0 bg-gradient-to-r from-violet-500 to-purple-600"></div>
                <div className="absolute inset-0 bg-gradient-to-r from-violet-600 to-purple-700 translate-y-full group-hover:translate-y-0 transition-transform duration-300"></div>
                <span className="relative z-10">Sign In</span>
              </button>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative overflow-hidden !pt-28 md:!pt-32 !pb-16 md:!pb-20 px-4 sm:px-6">
        <div className="relative z-10 max-w-7xl mx-auto px-4">
          <div className="text-center max-w-4xl mx-auto relative z-10">
            <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-gradient-to-r from-violet-500/10 to-purple-500/10 border border-violet-500/20 mb-8 hover:border-violet-500/40 transition-all cursor-pointer group">
              <Sparkles className="w-4 h-4 text-violet-400 group-hover:rotate-12 transition-transform" />
              <span className={`text-sm font-medium ${darkMode ? 'text-violet-300' : 'text-violet-600'}`}>
                AI-Powered Knowledge Search
              </span>
            </div>

            <h1
              className={`!text-4xl md:!text-5xl font-bold !mb-4 leading-tight ${
                darkMode
                  ? 'bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent'
                  : 'bg-gradient-to-r from-slate-900 via-violet-600 to-purple-600 bg-clip-text text-transparent'
              }`}
            >
              Your entire knowledge base,
              <br />
              right at your fingertips
            </h1>

            <p className={`!text-base md:!text-lg !mb-6 md:!mb-8 leading-relaxed ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
              Brydge connects your GitHub, Jira, Confluence, and Slack into a unified AI knowledge hub.
              <br />
              Ask questions in natural language and get instant answers from across all your tools.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
              <button
                onClick={handleLogin}
                style={{ paddingLeft: '2.25rem', paddingRight: '2.25rem', paddingTop: '1rem', paddingBottom: '1rem' }}
                className="group relative rounded-xl font-semibold text-base md:text-lg transition-all text-white shadow-xl hover:shadow-2xl overflow-hidden"
              >
                <div className="absolute inset-0 bg-gradient-to-r from-violet-500 to-purple-600"></div>
                <div className="absolute inset-0 bg-gradient-to-r from-violet-600 to-purple-700 translate-y-full group-hover:translate-y-0 transition-transform duration-300"></div>
                <div className="relative z-10 flex items-center gap-2">
                  Get Started
                  <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                </div>
              </button>
              <button
                style={{ paddingLeft: '2.25rem', paddingRight: '2.25rem', paddingTop: '1rem', paddingBottom: '1rem' }}
                className={`relative rounded-xl font-semibold text-base md:text-lg transition-all border overflow-hidden group ${
                  darkMode ? 'border-slate-700 text-white hover:border-violet-500' : 'border-slate-300 text-slate-900 hover:border-violet-500'
                }`}
              >
                <div
                  className={`absolute inset-0 ${darkMode ? 'bg-slate-800' : 'bg-slate-50'} translate-y-full group-hover:translate-y-0 transition-transform duration-300`}
                ></div>
                <span className="relative z-10">Get a Demo</span>
              </button>
            </div>
          </div>

          {/* Hero Visual - Animated Search Demo */}
          <div className="!mt-8 md:!mt-10 w-full flex justify-center relative">
            <div className="max-w-3xl w-full">
            <div
              className={`relative rounded-2xl border overflow-hidden shadow-2xl ${
                darkMode ? 'bg-slate-900/50 border-slate-800' : 'bg-white border-slate-200'
              }`}
            >
              {/* Mock Browser Chrome */}
              <div
                className={`flex items-center gap-2 px-4 py-3 border-b ${
                  darkMode ? 'border-slate-800 bg-slate-900/80' : 'border-slate-200 bg-slate-50'
                }`}
              >
                <div className="flex gap-2">
                  <div className="w-3 h-3 rounded-full bg-red-500"></div>
                  <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
                  <div className="w-3 h-3 rounded-full bg-green-500"></div>
                </div>
                <div
                  className={`flex-1 mx-4 px-3 py-1 rounded text-xs ${
                    darkMode ? 'bg-slate-800 text-slate-500' : 'bg-white text-slate-400'
                  }`}
                >
                  brydge.ai
                </div>
              </div>

              {/* Mock Search Interface */}
              <div className="p-6 md:p-7">
                <div
                  className={`relative rounded-xl border overflow-hidden ${
                    darkMode ? 'bg-slate-800 border-slate-700' : 'bg-slate-50 border-slate-200'
                  }`}
                >
                  <div className="flex items-center gap-3 px-6 py-4">
                    <Search className={`w-5 h-5 ${darkMode ? 'text-slate-500' : 'text-slate-400'}`} />
                    <div className={`flex-1 text-base ${darkMode ? 'text-slate-400' : 'text-slate-500'}`}>
                      <span className="animate-pulse">How do I deploy the authentication service?</span>
                    </div>
                  </div>
                  <div className="absolute inset-0 bg-gradient-to-r from-transparent via-violet-500/10 to-transparent animate-shimmer"></div>
                </div>

                {/* Mock Results */}
                <div className="mt-6 space-y-4">
                  {[
                    { icon: Github, title: 'README.md - auth-service', source: 'GitHub', color: 'gray' },
                    { icon: FileText, title: 'Deployment Guide', source: 'Confluence', color: 'blue' },
                    { icon: MessageSquare, title: '#engineering - deployment discussion', source: 'Slack', color: 'purple' },
                  ].map((result, i) => {
                    const Icon = result.icon
                    const bgColor =
                      result.color === 'gray'
                        ? 'from-gray-600 to-gray-800'
                        : result.color === 'blue'
                        ? 'from-blue-500 to-blue-700'
                        : 'from-purple-500 to-purple-700'
                    return (
                      <div
                        key={i}
                        className={`rounded-lg border transition-all hover:scale-[1.01] cursor-pointer ${
                          darkMode
                            ? 'bg-slate-900/50 border-slate-800 hover:border-violet-500/50'
                            : 'bg-white border-slate-200 hover:border-violet-500/50'
                        }`}
                        style={{ animationDelay: `${i * 0.1}s`, padding: '1rem' }}
                      >
                        <div className="flex items-center gap-3">
                          <div className={`w-10 h-10 rounded-lg flex items-center justify-center bg-gradient-to-br ${bgColor}`}>
                            <Icon className="w-5 h-5 text-white" />
                          </div>
                          <div className="flex-1">
                            <div className={`font-medium ${darkMode ? 'text-white' : 'text-slate-900'}`}>{result.title}</div>
                            <div className={`text-sm ${darkMode ? 'text-slate-500' : 'text-slate-500'}`}>{result.source}</div>
                          </div>
                          <ChevronRight className={`w-5 h-5 ${darkMode ? 'text-slate-600' : 'text-slate-400'}`} />
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>

              {/* Glow Effect */}
              <div className="absolute -inset-0.5 bg-gradient-to-r from-violet-500 to-purple-600 opacity-20 blur-2xl -z-10"></div>
            </div>
          </div>
        </div>

          {/* Integrations Preview */}
          <div className="!mt-8 md:!mt-10 flex flex-wrap items-center justify-center gap-4 md:gap-5">
            <span className={`text-sm font-medium ${darkMode ? 'text-slate-500' : 'text-slate-600'}`}>INTEGRATES WITH</span>
            {integrations.map((integration) => {
              return (
                <div
                  key={integration.name}
                  className={`flex items-center gap-2.5 px-4 py-2.5 rounded-xl border transition-all hover:scale-[1.02] cursor-pointer group ${
                    darkMode
                      ? 'bg-slate-900 border-slate-800 hover:border-violet-500/50'
                      : 'bg-white border-slate-200 hover:border-violet-500/50 shadow-sm'
                  }`}
                >
                  <div
                    className={`w-8 h-8 rounded-lg flex items-center justify-center border ${
                      darkMode ? 'bg-slate-700 border-slate-600/50' : 'bg-white border-slate-200'
                    }`}
                  >
                    <img
                      src={integration.iconSrc}
                      alt={integration.name}
                      className={`w-4.5 h-4.5 ${integration.invertInDark && darkMode ? 'invert' : ''}`}
                    />
                  </div>
                  <span className={`font-medium ${darkMode ? 'text-white' : 'text-slate-900'}`}>
                    {integration.name}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
        
      </section>

      {/* Features Section */}
      <section className={`relative !py-16 md:!py-20 px-4 sm:px-6`}>
        <div className="relative max-w-7xl mx-auto px-4">
          <div className="text-center mb-10 md:mb-12">
            <h2 className={`text-3xl md:text-4xl font-bold mb-3 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
              Everything you need to work smarter
            </h2>
            <p className={`text-base md:text-lg ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>Stop context switching. Start getting answers.</p>
      </div>

          <div className="grid md:grid-cols-3 gap-5 md:gap-6">
            {features.map((feature, index) => {
              const Icon = feature.icon
              return (
                <div
                  key={index}
                  className={`relative p-6 md:p-7 rounded-2xl border transition-all hover:scale-[1.01] cursor-pointer group ${
              darkMode 
                      ? 'bg-slate-900 border-slate-800 hover:border-violet-500/50'
                      : 'bg-white border-slate-200 hover:border-violet-500/50 shadow-sm hover:shadow-lg'
                  }`}
                >
                  <div className="absolute -inset-0.5 bg-gradient-to-r from-violet-500 to-purple-600 opacity-0 group-hover:opacity-20 blur-xl transition-opacity duration-500 rounded-2xl"></div>
                  <div className="relative">
                    <div className={`w-12 h-12 rounded-xl flex items-center justify-center mb-5 bg-gradient-to-br from-violet-500 to-purple-600 group-hover:scale-110 transition-transform duration-300`}>
                      <Icon className="w-6 h-6 text-white" />
                    </div>
                    <h3 className={`text-xl md:text-2xl font-bold mb-2.5 ${darkMode ? 'text-white' : 'text-slate-900'}`}>{feature.title}</h3>
                    <p className={`text-base md:text-lg ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>{feature.description}</p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* Use Cases Section */}
      <section className="relative !py-16 md:!py-20 px-4 sm:px-6">
        <div className="relative max-w-7xl mx-auto px-4">
          <div className="text-center mb-10 md:mb-12">
            <h2 className={`text-3xl md:text-4xl font-bold mb-3 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
              Built for engineering teams
            </h2>
            <p className={`text-base md:text-lg ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>Real problems, real solutions</p>
          </div>

          <div className="grid md:grid-cols-3 gap-5 md:gap-6">
            {useCases.map((useCase, index) => (
              <div
                key={index}
                className={`relative px-6 md:px-7 py-8 md:py-10 rounded-xl border group hover:scale-[1.01] transition-all cursor-pointer ${
                  darkMode
                    ? 'bg-slate-900/50 border-slate-800 hover:border-violet-500/50'
                    : 'bg-slate-50 border-slate-200 hover:border-violet-500/50'
                }`}
              >
                <div className="absolute inset-0 bg-gradient-to-br from-violet-500/0 to-purple-500/0 group-hover:from-violet-500/5 group-hover:to-purple-500/5 rounded-xl transition-all duration-300"></div>
                <div className="relative">
                  <div className="flex items-start gap-3 mb-3.5">
                    <CheckCircle className="w-6 h-6 text-emerald-500 flex-shrink-0 mt-1 group-hover:scale-110 transition-transform" />
                    <h3 className={`text-xl font-bold ${darkMode ? 'text-white' : 'text-slate-900'}`}>{useCase.title}</h3>
                  </div>
                  <p className={`text-base leading-relaxed ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>{useCase.description}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className={`relative !py-16 md:!py-20 px-4 sm:px-6`}>
        <div className="max-w-4xl mx-auto text-center relative">
          <h2 className={`text-3xl md:text-4xl font-bold mb-4 ${darkMode ? 'text-white' : 'text-slate-900'}`}>
            Ready to transform how your team finds information?
          </h2>
          <p className={`text-base md:text-lg mb-8 ${darkMode ? 'text-slate-400' : 'text-slate-600'}`}>
            Join teams elevating their productivity with effortless access to knowledge
          </p>
            <button
              onClick={handleLogin}
            className="group relative px-8 py-4 rounded-xl font-semibold text-base md:text-lg transition-all text-white shadow-xl hover:shadow-2xl overflow-hidden"
          >
            <div className="absolute inset-0 bg-gradient-to-r from-violet-500 to-purple-600"></div>
            <div className="absolute inset-0 bg-gradient-to-r from-violet-600 to-purple-700 translate-x-[-100%] group-hover:translate-x-0 transition-transform duration-500"></div>
            <div className="relative z-10 flex items-center justify-center gap-2">
              Request a Demo
              <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
            </div>
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className={`relative py-10 md:py-12 px-4 sm:px-6 border-t ${darkMode ? 'border-slate-800' : 'border-slate-200'}`}>
        <div className="max-w-6xl mx-auto">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4 md:gap-6">
            <button 
              onClick={() => navigate('/')}
              className="flex items-center gap-3 group cursor-pointer text-left"
            >
              <div className="relative">
                <img src={brydgeLogo} alt="Brydge" className="w-8 h-8 transition-transform group-hover:scale-110" />
                <div className="absolute inset-0 bg-violet-500 rounded-lg blur-lg opacity-0 group-hover:opacity-30 transition-opacity"></div>
              </div>
              <span
                className={`text-sm transition-colors ${darkMode ? 'text-slate-400 group-hover:text-violet-400' : 'text-slate-600 group-hover:text-violet-600'}`}
              >
                © 2025 Brydge. All rights reserved.
              </span>
            </button>
            <div className="flex items-center gap-6">
              <button className={`relative text-sm transition-colors group ${darkMode ? 'text-slate-400 hover:text-violet-400' : 'text-slate-600 hover:text-violet-600'}`}>
                <span className="relative z-10">Privacy Policy</span>
                <div
                  className={`absolute bottom-0 left-0 right-0 h-0.5 ${darkMode ? 'bg-violet-400' : 'bg-violet-600'} scale-x-0 group-hover:scale-x-100 transition-transform origin-left`}
                ></div>
              </button>
              <button className={`relative text-sm transition-colors group ${darkMode ? 'text-slate-400 hover:text-violet-400' : 'text-slate-600 hover:text-violet-600'}`}>
                <span className="relative z-10">Terms of Service</span>
                <div
                  className={`absolute bottom-0 left-0 right-0 h-0.5 ${darkMode ? 'bg-violet-400' : 'bg-violet-600'} scale-x-0 group-hover:scale-x-100 transition-transform origin-left`}
                ></div>
              </button>
              <button className={`relative text-sm transition-colors group ${darkMode ? 'text-slate-400 hover:text-violet-400' : 'text-slate-600 hover:text-violet-600'}`}>
                <span className="relative z-10">Contact</span>
                <div
                  className={`absolute bottom-0 left-0 right-0 h-0.5 ${darkMode ? 'bg-violet-400' : 'bg-violet-600'} scale-x-0 group-hover:scale-x-100 transition-transform origin-left`}
                ></div>
            </button>
          </div>
        </div>
      </div>
      </footer>
    </div>
  )
}

export default LandingPage
