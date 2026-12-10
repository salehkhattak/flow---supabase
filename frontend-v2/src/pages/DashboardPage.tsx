import { useEffect, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Clock,
  ExternalLink,
  Layers,
  MessageSquare,
  Plug,
  RefreshCw,
  Search,
  Sparkles,
  Zap,
} from 'lucide-react'
import AppShell from '../components/AppShell'
import { IntegrationBrandIcon, JiraIcon, SlackIcon } from '../components/BrandIcons'
import { useAuth } from '../contexts/AuthContext'
import {
  getBrydges,
  getDashboardActions,
  getDashboardDigest,
  getStats,
  refreshDashboardActions,
  refreshDashboardDigest,
  triggerSync,
  type ActionItem,
  type DigestItem,
} from '../lib/api'
import { subscribeToTableChanges } from '../lib/supabase'
import type { Brydge } from '../types/index'

export default function DashboardPage() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const [brydges, setBrydges] = useState<Brydge[]>([])
  const [digestItems, setDigestItems] = useState<DigestItem[]>([])
  const [actionItems, setActionItems] = useState<ActionItem[]>([])
  const [totalDocs, setTotalDocs] = useState<number>(0)
  const [loading, setLoading] = useState(true)
  const [refreshingDigest, setRefreshingDigest] = useState(false)
  const [refreshingActions, setRefreshingActions] = useState(false)
  const [syncingType, setSyncingType] = useState<string | null>(null)
  const [searchInput, setSearchInput] = useState('')

  const loadDashboard = useCallback(async () => {
    try {
      const [brydgesData, digestData, actionsData, statsData] = await Promise.allSettled([
        getBrydges(),
        getDashboardDigest(),
        getDashboardActions(),
        getStats(),
      ])

      if (brydgesData.status === 'fulfilled' && Array.isArray(brydgesData.value)) {
        setBrydges(brydgesData.value)
      }
      if (digestData.status === 'fulfilled' && digestData.value?.items) {
        setDigestItems(digestData.value.items)
      }
      if (actionsData.status === 'fulfilled' && actionsData.value?.items) {
        setActionItems(actionsData.value.items)
      }
      if (statsData.status === 'fulfilled' && typeof statsData.value?.total_documents === 'number') {
        setTotalDocs(statsData.value.total_documents)
      }
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    document.title = 'Overview — FLOW'
    loadDashboard()

    const unsubBrydges = subscribeToTableChanges('brydges', loadDashboard, 'dashboard-brydges')
    const unsubExecutions = subscribeToTableChanges('agent_executions', loadDashboard, 'dashboard-agents')
    return () => {
      unsubBrydges()
      unsubExecutions()
    }
  }, [loadDashboard])

  const handleRefreshDigest = async () => {
    setRefreshingDigest(true)
    try {
      const data = await refreshDashboardDigest()
      setDigestItems(data.items || [])
    } catch (err) {
      console.error('Failed to refresh digest:', err)
    } finally {
      setRefreshingDigest(false)
    }
  }

  const handleRefreshActions = async () => {
    setRefreshingActions(true)
    try {
      const data = await refreshDashboardActions()
      setActionItems(data.items || [])
    } catch (err) {
      console.error('Failed to refresh actions:', err)
    } finally {
      setRefreshingActions(false)
    }
  }

  const handleQuickSync = async (type: 'slack' | 'jira') => {
    const target = brydges.find((b) => b.brydge_type.toLowerCase() === type && b.is_active)
    if (!target) {
      navigate('/brydges')
      return
    }
    setSyncingType(type)
    try {
      await triggerSync(target.id)
      await loadDashboard()
    } catch (err) {
      console.error(`Failed to sync ${type}:`, err)
    } finally {
      setSyncingType(null)
    }
  }

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!searchInput.trim()) return
    navigate(`/search?q=${encodeURIComponent(searchInput.trim())}`)
  }

  const activeBrydges = brydges.filter((b) => b.is_active)
  const slackBrydge = brydges.find((b) => b.brydge_type.toLowerCase() === 'slack' && b.is_active)
  const jiraBrydge = brydges.find((b) => b.brydge_type.toLowerCase() === 'jira' && b.is_active)
  const indexedTotal = totalDocs

  const agents = [
    {
      name: 'Orchestrator Agent',
      responsibility: 'Cross-tool planning, intent routing & synthesis',
      status: activeBrydges.length > 0 ? 'Active' : 'Standby',
      progress: activeBrydges.length > 0 ? 100 : 35,
      result:
        activeBrydges.length > 0
          ? `Coordinating ${activeBrydges.length} connected integration${activeBrydges.length > 1 ? 's' : ''}`
          : 'Connect Slack or Jira to activate live routing',
    },
    {
      name: 'Slack Context Agent',
      responsibility: 'Channel thread ingestion & decision extraction',
      status: slackBrydge ? (slackBrydge.sync_status === 'syncing' ? 'Syncing' : 'Ready') : 'Disconnected',
      progress: slackBrydge ? (slackBrydge.sync_status === 'syncing' ? 68 : 100) : 0,
      result: slackBrydge
        ? `Sync status: ${slackBrydge.sync_status} (${slackBrydge.sync_progress}%)`
        : 'Awaiting Slack OAuth connection',
    },
    {
      name: 'Jira Triage Agent',
      responsibility: 'Sprint issue tracking & blocker correlation',
      status: jiraBrydge ? (jiraBrydge.sync_status === 'syncing' ? 'Syncing' : 'Ready') : 'Disconnected',
      progress: jiraBrydge ? (jiraBrydge.sync_status === 'syncing' ? 64 : 100) : 0,
      result: jiraBrydge
        ? `Sync status: ${jiraBrydge.sync_status} (${jiraBrydge.sync_progress}%)`
        : 'Awaiting Jira OAuth connection',
    },
  ]

  const firstName = user?.full_name?.split(' ')[0] || 'there'

  return (
    <AppShell
      title={`Welcome back, ${firstName}`}
      subtitle="Workflow overview · Agent execution · Slack & Jira status"
      actions={
        <>
          <button
            onClick={() => navigate('/brydges')}
            className="hidden sm:inline-flex items-center gap-2 px-4 py-2 rounded-full border border-foreground/15 bg-card hover:bg-secondary text-xs font-medium transition-colors cursor-pointer"
          >
            <Plug className="w-3.5 h-3.5" />
            Integrations
          </button>
          <button
            onClick={() => navigate('/chat')}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-foreground text-background hover:bg-foreground/90 text-xs font-medium transition-colors cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5" />
            Ask AI Agent
          </button>
        </>
      }
    >
      <div className="space-y-8">
        {/* Quick Command Search */}
        <form onSubmit={handleSearchSubmit} className="relative">
          <Search className="w-4 h-4 text-muted-foreground absolute left-4 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search across Slack threads, Jira tickets, GitHub PRs, and docs..."
            className="w-full rounded-2xl border border-foreground/12 bg-card pl-11 pr-32 py-3.5 text-sm placeholder:text-muted-foreground/70 focus:outline-none focus:border-foreground transition-colors shadow-xs"
          />
          <button
            type="submit"
            className="absolute right-2 top-1/2 -translate-y-1/2 inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-foreground text-background text-xs font-medium hover:bg-foreground/90 transition-colors cursor-pointer"
          >
            Search <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </form>

        {/* Workflow Overview KPI Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-2xl border border-foreground/10 bg-card p-5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
              Active Integrations
            </div>
            <div className="font-display text-4xl mt-2">{activeBrydges.length}</div>
            <div className="text-xs text-muted-foreground mt-1">
              Connected tools syncing
            </div>
          </div>
          <div className="rounded-2xl border border-foreground/10 bg-card p-5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
              Indexed Knowledge
            </div>
            <div className="font-display text-4xl mt-2">{indexedTotal}</div>
            <div className="text-xs text-muted-foreground mt-1">
              Threads, tickets & commits
            </div>
          </div>
          <div className="rounded-2xl border border-foreground/10 bg-card p-5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
              Digest Updates
            </div>
            <div className="font-display text-4xl mt-2">{digestItems.length}</div>
            <div className="text-xs text-muted-foreground mt-1">
              Recent workflow events
            </div>
          </div>
          <div className="rounded-2xl border border-foreground/10 bg-card p-5">
            <div className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
              Action Items
            </div>
            <div className="font-display text-4xl mt-2">{actionItems.length}</div>
            <div className="text-xs text-muted-foreground mt-1">
              Prioritized by AI agents
            </div>
          </div>
        </div>

        {/* Slack & Jira Connection Status */}
        <div className="grid md:grid-cols-2 gap-5">
          {/* Slack Card */}
          <div className="rounded-2xl border border-foreground/10 bg-card p-6 flex flex-col justify-between gap-5">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3.5">
                <div className="w-11 h-11 rounded-xl bg-secondary border border-foreground/10 flex items-center justify-center">
                  <SlackIcon className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold tracking-tight">Slack Integration</h2>
                  <p className="font-mono text-xs text-muted-foreground">
                    Channels, threads & incident context
                  </p>
                </div>
              </div>
              <span
                className={`inline-flex items-center gap-1.5 font-mono text-[11px] px-2.5 py-1 rounded-full border ${
                  slackBrydge
                    ? 'bg-emerald-500/10 text-emerald-700 border-emerald-600/20'
                    : 'bg-secondary text-muted-foreground border-foreground/10'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    slackBrydge ? 'bg-emerald-600' : 'bg-muted-foreground'
                  }`}
                />
                {slackBrydge ? 'Connected' : 'Not Connected'}
              </span>
            </div>

            <div className="flex items-center justify-between pt-4 border-t border-foreground/10 text-xs">
              <span className="font-mono text-muted-foreground">
                {slackBrydge
                  ? `Status: ${slackBrydge.sync_status} (${slackBrydge.sync_progress}%)`
                  : 'Connect Slack to ingest channel activity'}
              </span>
              <button
                onClick={() => handleQuickSync('slack')}
                disabled={syncingType === 'slack'}
                className="inline-flex items-center gap-1.5 font-medium text-foreground hover:underline cursor-pointer"
              >
                {syncingType === 'slack' ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Syncing...
                  </>
                ) : slackBrydge ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5" /> Sync Now
                  </>
                ) : (
                  <>
                    Connect Slack <ArrowRight className="w-3.5 h-3.5" />
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Jira Card */}
          <div className="rounded-2xl border border-foreground/10 bg-card p-6 flex flex-col justify-between gap-5">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3.5">
                <div className="w-11 h-11 rounded-xl bg-secondary border border-foreground/10 flex items-center justify-center">
                  <JiraIcon className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold tracking-tight">Jira Integration</h2>
                  <p className="font-mono text-xs text-muted-foreground">
                    Issues, sprints & blocker tracking
                  </p>
                </div>
              </div>
              <span
                className={`inline-flex items-center gap-1.5 font-mono text-[11px] px-2.5 py-1 rounded-full border ${
                  jiraBrydge
                    ? 'bg-emerald-500/10 text-emerald-700 border-emerald-600/20'
                    : 'bg-secondary text-muted-foreground border-foreground/10'
                }`}
              >
                <span
                  className={`w-1.5 h-1.5 rounded-full ${
                    jiraBrydge ? 'bg-emerald-600' : 'bg-muted-foreground'
                  }`}
                />
                {jiraBrydge ? 'Connected' : 'Not Connected'}
              </span>
            </div>

            <div className="flex items-center justify-between pt-4 border-t border-foreground/10 text-xs">
              <span className="font-mono text-muted-foreground">
                {jiraBrydge
                  ? `Status: ${jiraBrydge.sync_status} (${jiraBrydge.sync_progress}%)`
                  : 'Connect Jira to orchestrate sprint tickets'}
              </span>
              <button
                onClick={() => handleQuickSync('jira')}
                disabled={syncingType === 'jira'}
                className="inline-flex items-center gap-1.5 font-medium text-foreground hover:underline cursor-pointer"
              >
                {syncingType === 'jira' ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" /> Syncing...
                  </>
                ) : jiraBrydge ? (
                  <>
                    <RefreshCw className="w-3.5 h-3.5" /> Sync Now
                  </>
                ) : (
                  <>
                    Connect Jira <ArrowRight className="w-3.5 h-3.5" />
                  </>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Agent Execution Status */}
        <section className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-foreground" />
                <h2 className="text-base font-semibold tracking-tight">Agent Execution Status</h2>
              </div>
              <p className="text-xs text-muted-foreground mt-0.5">
                Live orchestration status, workflow progress, and execution results
              </p>
            </div>
            <button
              onClick={() => navigate('/chat')}
              className="inline-flex items-center gap-1.5 text-xs font-medium px-3.5 py-2 rounded-full border border-foreground/15 hover:bg-secondary transition-colors cursor-pointer self-start"
            >
              <MessageSquare className="w-3.5 h-3.5" />
              Open Agent Console
            </button>
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            {agents.map((agent) => (
              <div
                key={agent.name}
                className="rounded-xl border border-foreground/10 bg-background/60 p-4 space-y-3.5"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold">{agent.name}</div>
                    <div className="text-xs text-muted-foreground mt-0.5">
                      {agent.responsibility}
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full bg-secondary border border-foreground/10 shrink-0">
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        agent.progress === 100
                          ? 'bg-emerald-600'
                          : agent.progress > 0
                          ? 'bg-amber-500 animate-pulse'
                          : 'bg-muted-foreground'
                      }`}
                    />
                    {agent.status}
                  </span>
                </div>

                <div>
                  <div className="flex justify-between font-mono text-[11px] text-muted-foreground mb-1">
                    <span>Progress</span>
                    <span>{agent.progress}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-secondary overflow-hidden">
                    <div
                      className="h-full bg-foreground rounded-full transition-all duration-500"
                      style={{ width: `${agent.progress}%` }}
                    />
                  </div>
                </div>

                <div className="text-xs text-muted-foreground flex items-center gap-1.5">
                  <Activity className="w-3.5 h-3.5 shrink-0" />
                  <span className="truncate">{agent.result}</span>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Recent Activity (Digest) & Workflow Execution Details (Action Items) */}
        <div className="grid lg:grid-cols-2 gap-6">
          {/* Recent Activity */}
          <section className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Layers className="w-4 h-4 text-foreground" />
                <h2 className="text-base font-semibold tracking-tight">Recent Activity</h2>
              </div>
              <button
                onClick={handleRefreshDigest}
                disabled={refreshingDigest}
                className="inline-flex items-center gap-1.5 font-mono text-xs text-muted-foreground hover:text-foreground cursor-pointer"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${refreshingDigest ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            </div>

            {loading ? (
              <div className="py-10 text-center text-xs font-mono text-muted-foreground">
                Loading workflow digest...
              </div>
            ) : digestItems.length === 0 ? (
              <div className="rounded-xl border border-dashed border-foreground/15 p-8 text-center space-y-2">
                <Clock className="w-5 h-5 text-muted-foreground mx-auto" />
                <p className="text-sm font-medium">No recent activity yet</p>
                <p className="text-xs text-muted-foreground">
                  Connect and sync Slack, Jira, or GitHub to populate your live engineering digest.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {digestItems.map((item, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-foreground/10 bg-background/60 p-4 space-y-1.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-medium">{item.title}</span>
                      <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-muted-foreground shrink-0">
                        <IntegrationBrandIcon provider={item.source} className="w-3.5 h-3.5" />
                        {item.source}
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                      {item.description}
                    </p>
                    <div className="font-mono text-[10px] text-muted-foreground/80">
                      {item.timestamp}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Workflow Execution Details / Priority Actions */}
          <section className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Zap className="w-4 h-4 text-foreground" />
                <h2 className="text-base font-semibold tracking-tight">Workflow Execution Details</h2>
              </div>
              <button
                onClick={handleRefreshActions}
                disabled={refreshingActions}
                className="inline-flex items-center gap-1.5 font-mono text-xs text-muted-foreground hover:text-foreground cursor-pointer"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${refreshingActions ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            </div>

            {loading ? (
              <div className="py-10 text-center text-xs font-mono text-muted-foreground">
                Loading execution details...
              </div>
            ) : actionItems.length === 0 ? (
              <div className="rounded-xl border border-dashed border-foreground/15 p-8 text-center space-y-2">
                <CheckCircle2 className="w-5 h-5 text-muted-foreground mx-auto" />
                <p className="text-sm font-medium">All caught up</p>
                <p className="text-xs text-muted-foreground">
                  No pending action items detected across your connected tools.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {actionItems.map((item, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-foreground/10 bg-background/60 p-4 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-sm font-medium">{item.title}</span>
                      <span className="font-mono text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full bg-secondary border border-foreground/10 shrink-0">
                        {item.priority}
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                      {item.description}
                    </p>
                    <div className="flex items-center justify-between pt-1">
                      <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-muted-foreground">
                        <IntegrationBrandIcon provider={item.source} className="w-3.5 h-3.5" />
                        {item.source} · {item.timestamp}
                      </span>
                      {item.url && (
                        <a
                          href={item.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-xs font-medium hover:underline"
                        >
                          Open <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>
    </AppShell>
  )
}
