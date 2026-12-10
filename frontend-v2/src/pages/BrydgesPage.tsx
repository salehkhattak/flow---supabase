import { useEffect, useState, useCallback } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
} from 'lucide-react'
import AppShell from '../components/AppShell'
import { IntegrationBrandIcon } from '../components/BrandIcons'
import { disconnectBrydge, getBrydges, triggerSync } from '../lib/api'
import { subscribeToTableChanges } from '../lib/supabase'
import type { Brydge } from '../types/index'

interface ProviderSpec {
  type: 'slack' | 'jira' | 'github' | 'confluence'
  name: string
  category: string
  description: string
  capabilities: string[]
}

const PROVIDERS: ProviderSpec[] = [
  {
    type: 'slack',
    name: 'Slack',
    category: 'Communication & Incidents',
    description:
      'Ingest channel discussions, incident threads, and engineering decisions into FLOW.',
    capabilities: ['Channel Thread Sync', 'Action Extraction', 'Real-time Context'],
  },
  {
    type: 'jira',
    name: 'Jira',
    category: 'Issue & Sprint Tracking',
    description:
      'Synchronize sprint tickets, blockers, assignees, and issue transitions automatically.',
    capabilities: ['Sprint Ticket Sync', 'Blocker Detection', 'PR Correlation'],
  },
  {
    type: 'github',
    name: 'GitHub',
    category: 'Repositories & Pull Requests',
    description:
      'Index pull requests, commit history, and code review context across repositories.',
    capabilities: ['PR & Commit Sync', 'Code Context RAG', 'Branch Traceability'],
  },
  {
    type: 'confluence',
    name: 'Confluence',
    category: 'Engineering Documentation',
    description:
      'Connect RFCs, runbooks, and architecture pages so agents reason over live docs.',
    capabilities: ['RFC & Runbook Sync', 'Semantic Search', 'Citation Links'],
  },
]

function formatLastSync(date: string | null) {
  if (!date) return 'Never synced'
  const dateStr =
    date.includes('T') && !date.includes('Z') && !date.includes('+') ? `${date}Z` : date
  const syncDate = new Date(dateStr)
  const diffMs = Date.now() - syncDate.getTime()
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMins / 60)
  const diffDays = Math.floor(diffHours / 24)
  if (diffMins < 1) return 'Just now'
  if (diffMins < 60) return `${diffMins}m ago`
  if (diffHours < 24) return `${diffHours}h ago`
  return `${diffDays}d ago`
}

export default function BrydgesPage() {
  const [brydges, setBrydges] = useState<Brydge[]>([])
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState<Record<number, boolean>>({})
  const [syncingAll, setSyncingAll] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  const loadBrydges = useCallback(async () => {
    try {
      const data = await getBrydges()
      setBrydges(Array.isArray(data) ? data : [])
    } catch (error) {
      console.error('Failed to load integrations:', error)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    document.title = 'Integrations — FLOW'
    loadBrydges()

    const urlParams = new URLSearchParams(window.location.search)
    if (urlParams.get('github_connected') === 'true') {
      setNotice('GitHub connected successfully.')
      window.history.replaceState({}, document.title, window.location.pathname)
    } else if (urlParams.get('slack_connected') === 'true') {
      setNotice('Slack connected successfully.')
      window.history.replaceState({}, document.title, window.location.pathname)
    } else if (urlParams.get('jira_connected') === 'true') {
      setNotice('Jira connected successfully.')
      window.history.replaceState({}, document.title, window.location.pathname)
    }

    const unsub = subscribeToTableChanges('brydges', loadBrydges, 'integrations-brydges')
    return () => unsub()
  }, [loadBrydges])

  const handleSync = async (brydgeId: number) => {
    setSyncing((prev) => ({ ...prev, [brydgeId]: true }))
    try {
      await triggerSync(brydgeId)
      const pollInterval = setInterval(async () => {
        try {
          const updated = await getBrydges()
          setBrydges(Array.isArray(updated) ? updated : [])
          const target = updated.find((b: Brydge) => b.id === brydgeId)
          if (!target || target.sync_status !== 'syncing') {
            clearInterval(pollInterval)
            setSyncing((prev) => ({ ...prev, [brydgeId]: false }))
          }
        } catch {
          clearInterval(pollInterval)
          setSyncing((prev) => ({ ...prev, [brydgeId]: false }))
        }
      }, 1500)
    } catch (error) {
      console.error('Failed to trigger sync:', error)
      setSyncing((prev) => ({ ...prev, [brydgeId]: false }))
    }
  }

  const handleSyncAll = async () => {
    setSyncingAll(true)
    try {
      await Promise.all(brydges.filter((b) => b.is_active).map((b) => triggerSync(b.id)))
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
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
      })
      if (!response.ok) throw new Error(`HTTP ${response.status}`)
      const data = await response.json()
      if (data.authorization_url) {
        window.location.href = data.authorization_url
      } else {
        setNotice(`Unable to start ${type} OAuth flow. Check server OAuth configuration.`)
      }
    } catch (error) {
      console.error('Error initiating OAuth:', error)
      setNotice(`Failed to connect ${type}. Ensure backend OAuth credentials are configured.`)
    }
  }

  const handleDisconnect = async (brydgeId: number) => {
    if (!confirm('Disconnect this integration? Synced records for this tool will be removed.')) {
      return
    }
    try {
      await disconnectBrydge(brydgeId)
      await loadBrydges()
      setNotice('Integration disconnected.')
    } catch (error) {
      console.error('Failed to disconnect integration:', error)
      setNotice('Failed to disconnect integration.')
    }
  }

  const activeCount = brydges.filter((b) => b.is_active).length

  return (
    <AppShell
      title="Integrations"
      subtitle="Connect Slack, Jira, GitHub, and Confluence to power FLOW agents"
      actions={
        activeCount > 0 ? (
          <button
            onClick={handleSyncAll}
            disabled={syncingAll}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-foreground text-background hover:bg-foreground/90 disabled:opacity-60 text-xs font-medium transition-colors cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${syncingAll ? 'animate-spin' : ''}`} />
            {syncingAll ? 'Syncing All...' : 'Sync All Active'}
          </button>
        ) : undefined
      }
    >
      <div className="space-y-6">
        {notice && (
          <div className="rounded-xl border border-foreground/15 bg-card px-4 py-3 text-sm flex items-center justify-between">
            <span>{notice}</span>
            <button
              onClick={() => setNotice(null)}
              className="font-mono text-xs text-muted-foreground hover:text-foreground cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        )}

        {loading ? (
          <div className="rounded-2xl border border-foreground/10 bg-card p-12 text-center">
            <Loader2 className="w-6 h-6 animate-spin mx-auto text-muted-foreground" />
            <p className="font-mono text-xs text-muted-foreground mt-3">
              Loading integration status...
            </p>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 gap-6">
            {PROVIDERS.map((provider) => {
              const connected = brydges.find(
                (b) => b.brydge_type.toLowerCase() === provider.type && b.is_active
              )
              const isSyncing = connected
                ? syncing[connected.id] || connected.sync_status === 'syncing'
                : false

              return (
                <div
                  key={provider.type}
                  className="rounded-2xl border border-foreground/12 bg-card p-6 flex flex-col justify-between gap-6 hover:border-foreground/25 transition-all"
                >
                  <div className="space-y-4">
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex items-center gap-3.5">
                        <div className="w-12 h-12 rounded-xl bg-secondary border border-foreground/10 flex items-center justify-center">
                          <IntegrationBrandIcon provider={provider.type} className="w-6 h-6" />
                        </div>
                        <div>
                          <h2 className="text-lg font-semibold tracking-tight">{provider.name}</h2>
                          <p className="font-mono text-xs text-muted-foreground">
                            {provider.category}
                          </p>
                        </div>
                      </div>

                      {connected ? (
                        <span className="inline-flex items-center gap-1.5 font-mono text-[11px] px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-700 border border-emerald-600/20">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          Connected
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1.5 font-mono text-[11px] px-2.5 py-1 rounded-full bg-secondary text-muted-foreground border border-foreground/10">
                          Not Connected
                        </span>
                      )}
                    </div>

                    <p className="text-sm text-muted-foreground leading-relaxed">
                      {provider.description}
                    </p>

                    <div className="flex flex-wrap gap-2">
                      {provider.capabilities.map((cap) => (
                        <span
                          key={cap}
                          className="font-mono text-[11px] px-2.5 py-1 rounded-full bg-secondary text-foreground/80 border border-foreground/10"
                        >
                          {cap}
                        </span>
                      ))}
                    </div>
                  </div>

                  {connected ? (
                    <div className="pt-4 border-t border-foreground/10 space-y-4">
                      <div className="grid grid-cols-3 gap-3 text-xs">
                        <div>
                          <div className="font-mono text-[10px] uppercase text-muted-foreground">
                            Progress
                          </div>
                          <div className="font-medium mt-0.5">
                            {connected.sync_progress}%
                          </div>
                        </div>
                        <div>
                          <div className="font-mono text-[10px] uppercase text-muted-foreground">
                            Last Sync
                          </div>
                          <div className="font-medium mt-0.5 flex items-center gap-1">
                            <Clock className="w-3 h-3 text-muted-foreground" />
                            {formatLastSync(connected.last_sync_at)}
                          </div>
                        </div>
                        <div>
                          <div className="font-mono text-[10px] uppercase text-muted-foreground">
                            Status
                          </div>
                          <div className="font-medium mt-0.5 capitalize flex items-center gap-1">
                            {connected.sync_status === 'error' && (
                              <AlertCircle className="w-3 h-3 text-red-600" />
                            )}
                            {isSyncing ? 'Syncing' : connected.sync_status}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-2.5">
                        <button
                          onClick={() => handleSync(connected.id)}
                          disabled={isSyncing}
                          className="flex-1 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-full bg-foreground text-background hover:bg-foreground/90 disabled:opacity-60 text-xs font-medium transition-colors cursor-pointer"
                        >
                          <RefreshCw className={`w-3.5 h-3.5 ${isSyncing ? 'animate-spin' : ''}`} />
                          {isSyncing ? 'Syncing...' : 'Sync Now'}
                        </button>
                        <button
                          onClick={() => handleDisconnect(connected.id)}
                          className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-full border border-foreground/15 hover:bg-secondary text-xs font-medium text-muted-foreground hover:text-foreground transition-colors cursor-pointer"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                          Disconnect
                        </button>
                      </div>
                    </div>
                  ) : (
                    <div className="pt-4 border-t border-foreground/10">
                      <button
                        onClick={() => handleConnect(provider.type)}
                        className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-full bg-foreground text-background hover:bg-foreground/90 text-xs font-medium transition-colors cursor-pointer"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        Connect {provider.name}
                      </button>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>
    </AppShell>
  )
}
