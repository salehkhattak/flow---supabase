import { useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  Activity,
  Bot,
  LayoutDashboard,
  LogOut,
  Menu,
  Plug,
  Search,
  Settings,
  X,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { FlowLogo } from './BrandIcons'

interface AppShellProps {
  title: string
  subtitle?: string
  actions?: ReactNode
  children: ReactNode
}

const navItems = [
  { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
  { label: 'Agents & Chat', path: '/chat', icon: Bot },
  { label: 'Integrations', path: '/brydges', icon: Plug },
  { label: 'Search', path: '/search', icon: Search },
  { label: 'Settings', path: '/settings', icon: Settings },
]

export default function AppShell({ title, subtitle, actions, children }: AppShellProps) {
  const location = useLocation()
  const navigate = useNavigate()
  const { user, logout, supabaseConnected } = useAuth()
  const [mobileOpen, setMobileOpen] = useState(false)

  const displayName = user?.full_name?.trim() || user?.email || 'Engineer'
  const initials = displayName
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-background text-foreground noise-overlay flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col border-r border-foreground/10 bg-card/70 backdrop-blur-sm fixed inset-y-0 left-0 z-30">
        <div className="h-16 px-6 flex items-center justify-between border-b border-foreground/10">
          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-2.5 cursor-pointer group"
          >
            <FlowLogo className="w-6 h-6 text-foreground group-hover:scale-105 transition-transform" />
            <span className="font-display text-2xl tracking-tight">FLOW</span>
          </button>
          <span className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground bg-secondary px-2 py-0.5 rounded">
            AI
          </span>
        </div>

        <nav className="flex-1 px-3 py-5 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon
            const active = location.pathname === item.path
            return (
              <button
                key={item.path}
                onClick={() => navigate(item.path)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all cursor-pointer ${
                  active
                    ? 'bg-foreground text-background shadow-sm'
                    : 'text-muted-foreground hover:text-foreground hover:bg-secondary'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            )
          })}
        </nav>

        <div className="p-4 border-t border-foreground/10 space-y-3">
          <div className="rounded-xl bg-secondary/80 border border-foreground/10 px-3.5 py-2.5 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span
                className={`w-2 h-2 rounded-full ${
                  supabaseConnected ? 'bg-emerald-600 animate-pulse' : 'bg-amber-500'
                }`}
              />
              <span className="font-mono text-[11px] text-foreground">
                {supabaseConnected ? 'Supabase Live' : 'Local Engine'}
              </span>
            </div>
            <Activity className="w-3.5 h-3.5 text-muted-foreground" />
          </div>

          <div className="flex items-center justify-between gap-2 px-1">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-full bg-foreground text-background flex items-center justify-center text-xs font-mono shrink-0">
                {initials}
              </div>
              <div className="min-w-0">
                <div className="text-xs font-medium truncate">{displayName}</div>
                <div className="text-[11px] text-muted-foreground truncate">{user?.email}</div>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign out"
              className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors cursor-pointer"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-foreground/30 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] bg-card border-r border-foreground/10 flex flex-col h-full z-10">
            <div className="h-16 px-5 flex items-center justify-between border-b border-foreground/10">
              <div className="flex items-center gap-2.5">
                <FlowLogo className="w-6 h-6 text-foreground" />
                <span className="font-display text-2xl">FLOW</span>
              </div>
              <button
                onClick={() => setMobileOpen(false)}
                className="p-2 text-muted-foreground hover:text-foreground"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 px-3 py-4 space-y-1">
              {navItems.map((item) => {
                const Icon = item.icon
                const active = location.pathname === item.path
                return (
                  <button
                    key={item.path}
                    onClick={() => {
                      navigate(item.path)
                      setMobileOpen(false)
                    }}
                    className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                      active
                        ? 'bg-foreground text-background'
                        : 'text-muted-foreground hover:text-foreground hover:bg-secondary'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    <span>{item.label}</span>
                  </button>
                )
              })}
            </nav>
            <div className="p-4 border-t border-foreground/10">
              <button
                onClick={handleLogout}
                className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-foreground/15 text-sm font-medium hover:bg-secondary"
              >
                <LogOut className="w-4 h-4" />
                Sign out
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-background/85 backdrop-blur-md border-b border-foreground/10 px-4 sm:px-8 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 -ml-2 rounded-lg text-foreground hover:bg-secondary"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <h1 className="font-display text-2xl sm:text-[1.75rem] leading-none tracking-tight truncate">
                {title}
              </h1>
              {subtitle && (
                <p className="font-mono text-[11px] text-muted-foreground mt-0.5 truncate">
                  {subtitle}
                </p>
              )}
            </div>
          </div>
          {actions && <div className="flex items-center gap-2.5 shrink-0">{actions}</div>}
        </header>

        <main className="flex-1 p-4 sm:p-8 max-w-[1320px] w-full mx-auto">{children}</main>
      </div>
    </div>
  )
}
