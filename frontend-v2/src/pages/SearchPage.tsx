import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ExternalLink, Loader2, Search, Sparkles } from 'lucide-react'
import AppShell from '../components/AppShell'
import { IntegrationBrandIcon } from '../components/BrandIcons'
import { generateAIOverview, getBrydges, searchResults as searchResultsAPI } from '../lib/api'
import type { Brydge, Source } from '../types/index'

export default function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [query, setQuery] = useState(searchParams.get('q') || '')
  const [results, setResults] = useState<Source[]>([])
  const [aiOverview, setAiOverview] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingOverview, setLoadingOverview] = useState(false)
  const [hasSearched, setHasSearched] = useState(false)
  const [selectedSources, setSelectedSources] = useState<string[]>([])
  const [brydges, setBrydges] = useState<Brydge[]>([])

  const executeSearch = useCallback(async (searchQuery: string, filters?: string[]) => {
    if (!searchQuery.trim()) return
    setLoading(true)
    setHasSearched(true)
    setAiOverview('')

    try {
      const response = await searchResultsAPI(
        searchQuery.trim(),
        20,
        filters && filters.length > 0 ? filters : undefined
      )
      const items = response.results || []
      setResults(items)

      if (items.length > 0) {
        setLoadingOverview(true)
        try {
          const overviewRes = await generateAIOverview(searchQuery.trim(), items.slice(0, 8))
          setAiOverview(overviewRes.overview || '')
        } catch {
          setAiOverview('')
        } finally {
          setLoadingOverview(false)
        }
      }
    } catch (error) {
      console.error('Search failed:', error)
      setResults([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    document.title = 'Search — FLOW'
    getBrydges()
      .then((data) => setBrydges(Array.isArray(data) ? data : []))
      .catch(() => {})

    const initialQ = searchParams.get('q')
    if (initialQ) {
      setQuery(initialQ)
      executeSearch(initialQ)
    }
  }, [executeSearch, searchParams])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    setSearchParams({ q: query.trim() })
    executeSearch(query.trim(), selectedSources)
  }

  const toggleSource = (source: string) => {
    const next = selectedSources.includes(source)
      ? selectedSources.filter((s) => s !== source)
      : [...selectedSources, source]
    setSelectedSources(next)
    if (query.trim()) {
      executeSearch(query.trim(), next)
    }
  }

  const sources = ['slack', 'jira', 'github', 'confluence']
  const activeTypes = new Set(brydges.filter((b) => b.is_active).map((b) => b.brydge_type.toLowerCase()))

  return (
    <AppShell
      title="Knowledge Search"
      subtitle="Semantic search across Slack, Jira, GitHub, and Confluence"
    >
      <div className="space-y-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="relative">
            <Search className="w-4 h-4 text-muted-foreground absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search engineering threads, Jira issues, pull requests, and RFCs..."
              className="w-full rounded-2xl border border-foreground/15 bg-card pl-11 pr-28 py-4 text-sm focus:outline-none focus:border-foreground transition-colors"
            />
            <button
              type="submit"
              disabled={loading}
              className="absolute right-2 top-1/2 -translate-y-1/2 px-5 py-2.5 rounded-xl bg-foreground text-background hover:bg-foreground/90 text-xs font-medium transition-colors cursor-pointer"
            >
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground mr-1">
              Filter:
            </span>
            {sources.map((src) => {
              const selected = selectedSources.includes(src)
              return (
                <button
                  key={src}
                  type="button"
                  onClick={() => toggleSource(src)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium border transition-colors cursor-pointer capitalize ${
                    selected
                      ? 'bg-foreground text-background border-foreground'
                      : 'bg-card text-foreground border-foreground/15 hover:bg-secondary'
                  }`}
                >
                  <IntegrationBrandIcon provider={src} className="w-3.5 h-3.5" />
                  {src}
                  {activeTypes.has(src) && (
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
                  )}
                </button>
              )
            })}
          </div>
        </form>

        {(loadingOverview || aiOverview) && (
          <div className="rounded-2xl border border-foreground/15 bg-card p-6 space-y-3">
            <div className="flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-muted-foreground">
              <Sparkles className="w-4 h-4 text-foreground" />
              AI Synthesis
            </div>
            {loadingOverview ? (
              <div className="flex items-center gap-2 text-xs text-muted-foreground font-mono">
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                Synthesizing results...
              </div>
            ) : (
              <p className="text-sm leading-relaxed text-foreground/90 whitespace-pre-line">
                {aiOverview}
              </p>
            )}
          </div>
        )}

        {loading ? (
          <div className="rounded-2xl border border-foreground/10 bg-card p-12 text-center">
            <Loader2 className="w-6 h-6 animate-spin mx-auto text-muted-foreground" />
            <p className="font-mono text-xs text-muted-foreground mt-3">Searching workspace...</p>
          </div>
        ) : hasSearched && results.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-foreground/15 bg-card p-12 text-center space-y-2">
            <p className="text-sm font-medium">No matching records found</p>
            <p className="text-xs text-muted-foreground">
              Try broadening your query or syncing additional integrations.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {results.map((item, idx) => (
              <div
                key={item.source_id || idx}
                className="rounded-2xl border border-foreground/10 bg-card p-5 space-y-2 hover:border-foreground/25 transition-colors"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <IntegrationBrandIcon provider={item.source} className="w-4 h-4 shrink-0" />
                    <h3 className="text-sm font-semibold truncate">{item.title}</h3>
                  </div>
                  {item.url && (
                    <a
                      href={item.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-mono text-xs text-muted-foreground hover:text-foreground shrink-0"
                    >
                      Open <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed line-clamp-3">
                  {item.content}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  )
}
