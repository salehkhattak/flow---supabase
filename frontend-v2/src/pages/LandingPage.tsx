import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowRight,
  ArrowUpRight,
  Bot,
  CheckCircle2,
  GitBranch,
  Layers,
  Menu,
  ShieldCheck,
  Sparkles,
  Terminal,
  Workflow,
  X,
  Zap,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { ConfluenceIcon, FlowLogo, GitHubIcon, JiraIcon, SlackIcon } from '../components/BrandIcons'

/**
 * Subtle animated particle & orchestration network canvas inspired by Optimus.
 */
function OrchestrationCanvas() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let animationFrameId: number
    let width = 0
    let height = 0

    interface Node {
      x: number
      y: number
      vx: number
      vy: number
      radius: number
      pulse: number
    }

    const nodes: Node[] = []
    const NODE_COUNT = 34

    const resize = () => {
      const rect = canvas.getBoundingClientRect()
      const dpr = Math.min(window.devicePixelRatio || 1, 2)
      width = rect.width
      height = rect.height
      canvas.width = width * dpr
      canvas.height = height * dpr
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }

    resize()
    window.addEventListener('resize', resize)

    for (let i = 0; i < NODE_COUNT; i++) {
      nodes.push({
        x: Math.random() * (width || 600),
        y: Math.random() * (height || 400),
        vx: (Math.random() - 0.5) * 0.45,
        vy: (Math.random() - 0.5) * 0.45,
        radius: 1.8 + Math.random() * 2,
        pulse: Math.random() * Math.PI * 2,
      })
    }

    const render = () => {
      ctx.clearRect(0, 0, width, height)

      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i]
        a.x += a.vx
        a.y += a.vy
        a.pulse += 0.025

        if (a.x < 16 || a.x > width - 16) a.vx *= -1
        if (a.y < 16 || a.y > height - 16) a.vy *= -1

        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j]
          const dx = a.x - b.x
          const dy = a.y - b.y
          const dist = Math.sqrt(dx * dx + dy * dy)
          if (dist < 135) {
            const alpha = (1 - dist / 135) * 0.18
            ctx.strokeStyle = `rgba(8, 5, 3, ${alpha})`
            ctx.lineWidth = 1
            ctx.beginPath()
            ctx.moveTo(a.x, a.y)
            ctx.lineTo(b.x, b.y)
            ctx.stroke()
          }
        }
      }

      for (const node of nodes) {
        const glow = 0.35 + Math.sin(node.pulse) * 0.25
        ctx.fillStyle = `rgba(8, 5, 3, ${glow})`
        ctx.beginPath()
        ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2)
        ctx.fill()
      }

      animationFrameId = requestAnimationFrame(render)
    }

    render()

    return () => {
      cancelAnimationFrame(animationFrameId)
      window.removeEventListener('resize', resize)
    }
  }, [])

  return <canvas ref={canvasRef} className="w-full h-full block" />
}

export default function LandingPage() {
  const navigate = useNavigate()
  const { isAuthenticated } = useAuth()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [scrolled, setScrolled] = useState(false)

  useEffect(() => {
    document.title = 'FLOW — Engineering Workflows, Orchestrated by AI'
    const onScroll = () => setScrolled(window.scrollY > 24)
    window.addEventListener('scroll', onScroll)
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  const handlePrimaryCTA = () => {
    navigate(isAuthenticated ? '/dashboard' : '/login')
  }

  const scrollToSection = (id: string) => {
    setMobileMenuOpen(false)
    const el = document.getElementById(id)
    if (el) el.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <div className="landing-reset min-h-screen bg-background text-foreground noise-overlay overflow-x-hidden">
      {/* Header */}
      <header
        className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
          scrolled
            ? 'bg-background/85 backdrop-blur-md border-b border-foreground/10'
            : 'bg-transparent'
        }`}
      >
        <nav className="max-w-[1360px] mx-auto px-6 lg:px-10 h-20 flex items-center justify-between">
          <a href="#" className="flex items-center gap-2.5 group">
            <FlowLogo className="w-7 h-7 text-foreground transition-transform duration-300 group-hover:scale-105" />
            <span className="font-display text-2xl tracking-tight">FLOW</span>
            <span className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground border border-foreground/15 rounded px-1.5 py-0.5">
              v2.0
            </span>
          </a>

          <div className="hidden md:flex items-center gap-10">
            {[
              { label: 'Features', id: 'features' },
              { label: 'Orchestration', id: 'orchestration' },
              { label: 'Integrations', id: 'integrations' },
              { label: 'Agents', id: 'agents' },
              { label: 'Preview', id: 'preview' },
            ].map((item) => (
              <button
                key={item.id}
                onClick={() => scrollToSection(item.id)}
                className="text-sm text-foreground/70 hover:text-foreground transition-colors relative group cursor-pointer"
              >
                {item.label}
                <span className="absolute -bottom-1 left-0 w-0 h-px bg-foreground transition-all duration-300 group-hover:w-full" />
              </button>
            ))}
          </div>

          <div className="hidden md:flex items-center gap-4">
            <button
              onClick={() => navigate('/login')}
              className="text-sm text-foreground/75 hover:text-foreground transition-colors cursor-pointer"
            >
              {isAuthenticated ? 'Dashboard' : 'Sign in'}
            </button>
            <button
              onClick={handlePrimaryCTA}
              className="inline-flex items-center gap-2 bg-foreground text-background hover:bg-foreground/90 text-sm font-medium px-5 py-2.5 rounded-full transition-all cursor-pointer"
            >
              Get Started
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          <button
            className="md:hidden p-2 text-foreground"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label="Toggle navigation"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </nav>

        {/* Mobile Menu */}
        {mobileMenuOpen && (
          <div className="md:hidden bg-background border-b border-foreground/10 px-6 py-6 space-y-4">
            {[
              { label: 'Features', id: 'features' },
              { label: 'Orchestration', id: 'orchestration' },
              { label: 'Integrations', id: 'integrations' },
              { label: 'Agents', id: 'agents' },
              { label: 'Preview', id: 'preview' },
            ].map((item) => (
              <button
                key={item.id}
                onClick={() => scrollToSection(item.id)}
                className="block w-full text-left font-display text-2xl text-foreground/85 hover:text-foreground py-1"
              >
                {item.label}
              </button>
            ))}
            <div className="pt-4 border-t border-foreground/10 flex items-center gap-3">
              <button
                onClick={() => navigate('/login')}
                className="px-4 py-2.5 rounded-full border border-foreground/20 text-sm font-medium"
              >
                Sign in
              </button>
              <button
                onClick={handlePrimaryCTA}
                className="flex-1 px-5 py-2.5 rounded-full bg-foreground text-background text-sm font-medium"
              >
                Get Started
              </button>
            </div>
          </div>
        )}
      </header>

      {/* Hero Section */}
      <section className="relative pt-32 pb-20 lg:pt-40 lg:pb-28 border-b border-foreground/10">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10">
          <div className="grid lg:grid-cols-12 gap-12 lg:gap-8 items-center">
            <div className="lg:col-span-7 space-y-8">
              <div className="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-secondary border border-foreground/10">
                <span className="w-2 h-2 rounded-full bg-emerald-600 animate-pulse" />
                <span className="font-mono text-xs uppercase tracking-wider text-muted-foreground">
                  AI Engineering Workflow Platform
                </span>
              </div>

              <h1 className="font-display text-5xl sm:text-7xl lg:text-[5.25rem] leading-[0.98] tracking-tight text-foreground">
                Engineering workflows.{' '}
                <span className="italic text-muted-foreground">Orchestrated by AI.</span>
              </h1>

              <p className="text-lg sm:text-xl text-muted-foreground max-w-2xl leading-relaxed">
                Connect your tools, coordinate intelligent agents, and move engineering work
                forward — all through one unified platform.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <button
                  onClick={handlePrimaryCTA}
                  className="inline-flex items-center gap-2.5 bg-foreground text-background hover:bg-foreground/90 px-7 py-3.5 rounded-full text-sm font-medium transition-all shadow-sm cursor-pointer"
                >
                  Get Started
                  <ArrowRight className="w-4 h-4" />
                </button>
                <button
                  onClick={() => scrollToSection('preview')}
                  className="inline-flex items-center gap-2 bg-card hover:bg-secondary text-foreground border border-foreground/15 px-7 py-3.5 rounded-full text-sm font-medium transition-all cursor-pointer"
                >
                  Explore Platform
                  <ArrowUpRight className="w-4 h-4 text-muted-foreground" />
                </button>
              </div>

              {/* Hero Metrics Strip */}
              <div className="grid grid-cols-3 gap-6 pt-8 border-t border-foreground/10 max-w-xl">
                <div>
                  <div className="font-display text-3xl sm:text-4xl text-foreground">4 Tools</div>
                  <div className="font-mono text-xs text-muted-foreground mt-1">
                    Slack · Jira · GitHub · Docs
                  </div>
                </div>
                <div>
                  <div className="font-display text-3xl sm:text-4xl text-foreground">Real-time</div>
                  <div className="font-mono text-xs text-muted-foreground mt-1">
                    Supabase Sync & Auth
                  </div>
                </div>
                <div>
                  <div className="font-display text-3xl sm:text-4xl text-foreground">Multi-Agent</div>
                  <div className="font-mono text-xs text-muted-foreground mt-1">
                    Triage · Context · Actions
                  </div>
                </div>
              </div>
            </div>

            {/* Animated AI Orchestration Visual */}
            <div className="lg:col-span-5">
              <div className="relative rounded-2xl border border-foreground/12 bg-card shadow-[0_24px_60px_-24px_rgba(8,5,3,0.12)] overflow-hidden p-6">
                <div className="absolute inset-0 opacity-75 pointer-events-none">
                  <OrchestrationCanvas />
                </div>

                <div className="relative z-10 space-y-4">
                  <div className="flex items-center justify-between border-b border-foreground/10 pb-3">
                    <div className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full bg-emerald-600 animate-pulse" />
                      <span className="font-mono text-xs uppercase tracking-wider text-foreground">
                        Orchestrator Active
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-muted-foreground">
                      flow.engine / live
                    </span>
                  </div>

                  {/* Agent Node Cards */}
                  <div className="space-y-3">
                    <div className="rounded-xl bg-background/90 backdrop-blur border border-foreground/10 p-3.5 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-secondary flex items-center justify-center">
                          <SlackIcon className="w-5 h-5" />
                        </div>
                        <div>
                          <div className="text-sm font-medium">Slack Context Agent</div>
                          <div className="font-mono text-[11px] text-muted-foreground">
                            Indexed #eng-incidents · 18 threads
                          </div>
                        </div>
                      </div>
                      <span className="font-mono text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-700 border border-emerald-600/20">
                        Synced
                      </span>
                    </div>

                    <div className="rounded-xl bg-background/90 backdrop-blur border border-foreground/10 p-3.5 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-secondary flex items-center justify-center">
                          <JiraIcon className="w-5 h-5" />
                        </div>
                        <div>
                          <div className="text-sm font-medium">Jira Triage Agent</div>
                          <div className="font-mono text-[11px] text-muted-foreground">
                            Linked FLOW-142 → PR #89
                          </div>
                        </div>
                      </div>
                      <span className="font-mono text-[11px] px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-800 border border-amber-600/20">
                        Running
                      </span>
                    </div>

                    <div className="rounded-xl bg-background/90 backdrop-blur border border-foreground/10 p-3.5 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-secondary flex items-center justify-center">
                          <GitHubIcon className="w-5 h-5 text-foreground" />
                        </div>
                        <div>
                          <div className="text-sm font-medium">Execution & Digest Agent</div>
                          <div className="font-mono text-[11px] text-muted-foreground">
                            3 action items surfaced
                          </div>
                        </div>
                      </div>
                      <span className="font-mono text-[11px] px-2 py-0.5 rounded-full bg-secondary text-foreground border border-foreground/15">
                        Ready
                      </span>
                    </div>
                  </div>

                  <div className="pt-2 flex items-center justify-between text-xs text-muted-foreground font-mono">
                    <span>Supabase Realtime Stream</span>
                    <span>&lt;45ms latency</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Integration Showcase Strip (Slack & Jira Focus) */}
      <section id="integrations" className="py-24 lg:py-32 border-b border-foreground/10">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-14">
            <div>
              <p className="font-mono text-xs uppercase tracking-widest text-muted-foreground mb-3">
                Integrations
              </p>
              <h2 className="font-display text-4xl sm:text-5xl tracking-tight">
                Works with the tools your engineering team runs on.
              </h2>
            </div>
            <p className="text-muted-foreground max-w-md text-base">
              Native OAuth connections for Slack, Jira, GitHub, and Confluence keep every ticket,
              thread, and commit synchronized in real time.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              {
                name: 'Slack',
                role: 'Communication & Alerts',
                detail:
                  'Capture engineering decisions, incident threads, and action items directly from channels.',
                icon: <SlackIcon className="w-6 h-6" />,
                badge: 'Primary',
              },
              {
                name: 'Jira',
                role: 'Issue & Sprint Tracking',
                detail:
                  'Inspect blockers, sync ticket status, and connect sprint issues to live code changes.',
                icon: <JiraIcon className="w-6 h-6" />,
                badge: 'Primary',
              },
              {
                name: 'GitHub',
                role: 'Code & Pull Requests',
                detail:
                  'Correlate commits, pull requests, and repository history with team discussions.',
                icon: <GitHubIcon className="w-6 h-6 text-foreground" />,
                badge: 'Connected',
              },
              {
                name: 'Confluence',
                role: 'Engineering Docs',
                detail:
                  'Surface architecture specs, RFCs, and runbooks alongside active workflow runs.',
                icon: <ConfluenceIcon className="w-6 h-6" />,
                badge: 'Connected',
              },
            ].map((item) => (
              <div
                key={item.name}
                className="group rounded-2xl border border-foreground/10 bg-card p-6 hover:border-foreground/25 transition-all duration-300 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <div className="w-11 h-11 rounded-xl bg-secondary border border-foreground/10 flex items-center justify-center">
                      {item.icon}
                    </div>
                    <span className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground px-2.5 py-1 rounded-full bg-secondary">
                      {item.badge}
                    </span>
                  </div>
                  <h3 className="text-lg font-semibold tracking-tight">{item.name}</h3>
                  <p className="font-mono text-xs text-muted-foreground mt-0.5">{item.role}</p>
                  <p className="text-sm text-muted-foreground mt-4 leading-relaxed">
                    {item.detail}
                  </p>
                </div>
                <button
                  onClick={handlePrimaryCTA}
                  className="mt-6 inline-flex items-center gap-1.5 text-xs font-medium text-foreground/80 group-hover:text-foreground cursor-pointer"
                >
                  Configure in FLOW <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Capabilities / Features */}
      <section id="features" className="py-24 lg:py-32">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10">
          <div className="max-w-2xl mb-16">
            <p className="font-mono text-xs uppercase tracking-widest text-muted-foreground mb-3">
              Capabilities
            </p>
            <h2 className="font-display text-4xl sm:text-5xl tracking-tight">
              Everything you need to orchestrate engineering execution.
            </h2>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                icon: Workflow,
                title: 'Unified Workflow Digest',
                description:
                  'Automatically synthesize daily engineering activity across Slack, Jira, GitHub, and Confluence into a single actionable brief.',
              },
              {
                icon: Bot,
                title: 'Specialized AI Agents',
                description:
                  'Coordinate purpose-built agents for Jira triage, Slack summarization, repository search, and cross-tool reasoning.',
              },
              {
                icon: ShieldCheck,
                title: 'Supabase PostgreSQL & Auth',
                description:
                  'Backed by Supabase PostgreSQL, Auth, and Realtime so workflow state, team sessions, and sync progress stay live.',
              },
            ].map((feature) => {
              const Icon = feature.icon
              return (
                <div
                  key={feature.title}
                  className="rounded-2xl border border-foreground/10 bg-card p-8 hover:shadow-sm transition-all"
                >
                  <div className="w-11 h-11 rounded-xl bg-secondary border border-foreground/10 flex items-center justify-center mb-6">
                    <Icon className="w-5 h-5 text-foreground" />
                  </div>
                  <h3 className="text-xl font-semibold tracking-tight mb-3">{feature.title}</h3>
                  <p className="text-sm text-muted-foreground leading-relaxed">
                    {feature.description}
                  </p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* High-Contrast Dark Orchestration Section (Signature Optimus Section) */}
      <section id="orchestration" className="py-24 lg:py-32 bg-foreground text-background">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10">
          <div className="grid lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-6 space-y-8">
              <div>
                <p className="font-mono text-xs uppercase tracking-widest text-background/60 mb-3">
                  Orchestration
                </p>
                <h2 className="font-display text-4xl sm:text-6xl tracking-tight leading-[1.02]">
                  Three steps. <span className="italic text-background/70">Zero context switching.</span>
                </h2>
              </div>

              <div className="space-y-6 pt-2">
                {[
                  {
                    step: '01',
                    title: 'Connect Slack, Jira, and GitHub',
                    desc: 'Authenticate your workspace tools via OAuth and index live engineering context.',
                  },
                  {
                    step: '02',
                    title: 'Coordinate intelligent agents',
                    desc: 'FLOW agents cross-reference tickets, threads, and PRs to surface blockers and next actions.',
                  },
                  {
                    step: '03',
                    title: 'Ship with real-time visibility',
                    desc: 'Track agent execution status, sync progress, and team digests from one unified console.',
                  },
                ].map((item) => (
                  <div key={item.step} className="flex gap-5 border-t border-background/15 pt-5">
                    <span className="font-mono text-xs text-background/60 pt-1">{item.step}</span>
                    <div>
                      <h3 className="text-lg font-medium">{item.title}</h3>
                      <p className="text-sm text-background/70 mt-1 leading-relaxed">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-6">
              <div className="rounded-2xl border border-background/15 bg-background/5 p-6 font-mono text-xs space-y-4">
                <div className="flex items-center justify-between border-b border-background/15 pb-3 text-background/70">
                  <span className="flex items-center gap-2">
                    <Terminal className="w-4 h-4" />
                    flow.orchestrator.ts
                  </span>
                  <span>active</span>
                </div>
                <pre className="text-background/90 overflow-x-auto leading-relaxed">
{`const workflow = await flow.orchestrate({
  sources: ["slack", "jira", "github"],
  agents: ["triage-agent", "context-rag", "action-planner"],
  realtime: supabase.channel("flow-executions"),
});

// Output:
// ✓ Slack #eng-platform: 14 messages correlated
// ✓ Jira FLOW-204: blocker linked to PR #118
// ✓ Digest & Action Items synced to Dashboard`}
                </pre>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Agent Experience Section */}
      <section id="agents" className="py-24 lg:py-32 border-b border-foreground/10">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-14">
            <div>
              <p className="font-mono text-xs uppercase tracking-widest text-muted-foreground mb-3">
                Agent Experience
              </p>
              <h2 className="font-display text-4xl sm:text-5xl tracking-tight">
                Transparent execution, from prompt to resolution.
              </h2>
            </div>
            <button
              onClick={handlePrimaryCTA}
              className="inline-flex items-center gap-2 text-sm font-medium border border-foreground/15 rounded-full px-5 py-2.5 hover:bg-secondary transition-colors cursor-pointer self-start"
            >
              Open Agent Console <ArrowRight className="w-4 h-4" />
            </button>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {[
              {
                name: 'Orchestrator Agent',
                role: 'Workflow Planning & Routing',
                status: 'Active',
                progress: 92,
                result: 'Routes queries across Slack, Jira, GitHub & Confluence.',
              },
              {
                name: 'Jira & Sprint Agent',
                role: 'Ticket Triage & Blocker Detection',
                status: 'Synced',
                progress: 100,
                result: 'Identifies overdue issues and links related PRs.',
              },
              {
                name: 'Slack Context Agent',
                role: 'Thread Synthesis & Action Items',
                status: 'Streaming',
                progress: 78,
                result: 'Extracts decisions and urgent follow-ups in real time.',
              },
            ].map((agent) => (
              <div
                key={agent.name}
                className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-5"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <h3 className="text-base font-semibold">{agent.name}</h3>
                    <p className="font-mono text-xs text-muted-foreground mt-0.5">{agent.role}</p>
                  </div>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[11px] px-2.5 py-1 rounded-full bg-secondary text-foreground">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-600 animate-pulse" />
                    {agent.status}
                  </span>
                </div>

                <div>
                  <div className="flex justify-between font-mono text-[11px] text-muted-foreground mb-1.5">
                    <span>Execution progress</span>
                    <span>{agent.progress}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-secondary overflow-hidden">
                    <div
                      className="h-full bg-foreground rounded-full transition-all"
                      style={{ width: `${agent.progress}%` }}
                    />
                  </div>
                </div>

                <p className="text-sm text-muted-foreground">{agent.result}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Product Dashboard Preview */}
      <section id="preview" className="py-24 lg:py-32 border-b border-foreground/10">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <p className="font-mono text-xs uppercase tracking-widest text-muted-foreground mb-3">
              Platform Preview
            </p>
            <h2 className="font-display text-4xl sm:text-5xl tracking-tight">
              A calm, high-signal command center.
            </h2>
            <p className="text-muted-foreground mt-4">
              Inspect live workflow digests, Slack and Jira connection health, and AI agent runs
              in one cohesive workspace.
            </p>
          </div>

          <div className="rounded-2xl border border-foreground/15 bg-card shadow-[0_30px_80px_-30px_rgba(8,5,3,0.14)] overflow-hidden">
            {/* Mock Window Chrome */}
            <div className="px-5 py-3.5 border-b border-foreground/10 bg-secondary/50 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-foreground/20" />
                <span className="w-2.5 h-2.5 rounded-full bg-foreground/20" />
                <span className="w-2.5 h-2.5 rounded-full bg-foreground/20" />
                <span className="font-mono text-xs text-muted-foreground ml-3">
                  app.flow / dashboard
                </span>
              </div>
              <span className="font-mono text-[11px] text-emerald-700 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5" /> Connected to Supabase
              </span>
            </div>

            <div className="p-6 lg:p-8 grid lg:grid-cols-12 gap-6 bg-background/60">
              <div className="lg:col-span-3 space-y-2 border-r border-foreground/10 pr-4">
                {['Overview', 'AI Agents & Chat', 'Integrations', 'Knowledge Search', 'Settings'].map(
                  (nav, idx) => (
                    <div
                      key={nav}
                      className={`px-3.5 py-2.5 rounded-xl text-sm font-medium ${
                        idx === 0
                          ? 'bg-foreground text-background'
                          : 'text-muted-foreground hover:bg-secondary'
                      }`}
                    >
                      {nav}
                    </div>
                  )
                )}
              </div>

              <div className="lg:col-span-9 space-y-6">
                <div className="grid sm:grid-cols-3 gap-4">
                  <div className="rounded-xl border border-foreground/10 bg-card p-4">
                    <div className="font-mono text-xs text-muted-foreground">Slack Status</div>
                    <div className="flex items-center gap-2 mt-2 font-medium">
                      <SlackIcon className="w-4 h-4" /> Connected & Synced
                    </div>
                  </div>
                  <div className="rounded-xl border border-foreground/10 bg-card p-4">
                    <div className="font-mono text-xs text-muted-foreground">Jira Status</div>
                    <div className="flex items-center gap-2 mt-2 font-medium">
                      <JiraIcon className="w-4 h-4" /> Active Sprint Synced
                    </div>
                  </div>
                  <div className="rounded-xl border border-foreground/10 bg-card p-4">
                    <div className="font-mono text-xs text-muted-foreground">Agents Online</div>
                    <div className="flex items-center gap-2 mt-2 font-medium">
                      <Sparkles className="w-4 h-4" /> 3 Orchestrators Ready
                    </div>
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div className="rounded-xl border border-foreground/10 bg-card p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold">Workflow Digest</span>
                      <Layers className="w-4 h-4 text-muted-foreground" />
                    </div>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                      • PR #118 merged to main — Auth token refresh verified
                    </p>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                      • #eng-ops resolved Redis latency spike with Jira FLOW-209
                    </p>
                  </div>
                  <div className="rounded-xl border border-foreground/10 bg-card p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold">Priority Actions</span>
                      <Zap className="w-4 h-4 text-muted-foreground" />
                    </div>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                      • Review Jira FLOW-214: OAuth callback timeout investigation
                    </p>
                    <p className="text-xs text-muted-foreground leading-relaxed">
                      • Approve deployment checklist in #release-v2
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Final CTA & Footer */}
      <section className="py-24 lg:py-32">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10 text-center space-y-6">
          <h2 className="font-display text-4xl sm:text-6xl tracking-tight">
            Ready to orchestrate your engineering flow?
          </h2>
          <p className="text-muted-foreground max-w-xl mx-auto">
            Sign in to connect Slack, Jira, GitHub, and Confluence and start running AI-powered
            engineering workflows.
          </p>
          <div className="pt-2">
            <button
              onClick={handlePrimaryCTA}
              className="inline-flex items-center gap-2.5 bg-foreground text-background hover:bg-foreground/90 px-8 py-4 rounded-full text-sm font-medium transition-all cursor-pointer"
            >
              Get Started with FLOW
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </section>

      <footer className="border-t border-foreground/10 py-12">
        <div className="max-w-[1360px] mx-auto px-6 lg:px-10 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <FlowLogo className="w-5 h-5 text-foreground" />
            <span className="font-display text-xl">FLOW</span>
            <span className="font-mono text-xs text-muted-foreground">
              — AI Engineering Workflow Orchestration
            </span>
          </div>
          <div className="flex items-center gap-6 font-mono text-xs text-muted-foreground">
            <span className="flex items-center gap-1.5">
              <GitBranch className="w-3.5 h-3.5" /> Supabase PostgreSQL & Realtime
            </span>
            <span>© {new Date().getFullYear()} FLOW</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
