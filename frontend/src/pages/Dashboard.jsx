import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { api } from '../api/client'
import { KPIGrid, MetricsBarChart } from '../components/Chart'
import { StatusBadge } from '../components/RoleBadge'
import { useToast } from '../components/Toast'

const PROVIDER_LABELS = {
  github: 'GitHub',
  pypi: 'PyPI',
  hackernews: 'Hacker News',
}

const METRIC_LABELS = {
  stars: 'Stars',
  open_issues: 'Open Issues',
  downloads_last_week: 'Downloads (Last Week)',
  hn_points: 'HN Points',
}

export function Dashboard() {
  const { user, isAdmin, isManager, teams, selectedTeamId, setSelectedTeamId, canManageTeam } = useAuth()
  const { toast } = useToast()
  const [summary, setSummary] = useState(null)
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [providerFilter, setProviderFilter] = useState('')
  const [metricFilter, setMetricFilter] = useState('')
  const [page, setPage] = useState(0)
  const pageSize = 20
  const [total, setTotal] = useState(0)
  const [syncing, setSyncing] = useState(false)

  // Determine the active team ID:
  // - Admin: uses selectedTeamId (or user.team_id if no team selected)
  // - Manager/Member: uses user.team_id
  const activeTeamId = isAdmin ? (selectedTeamId || user?.team_id) : user?.team_id

  const fetchData = async () => {
    try {
      setLoading(true)
      const [summaryRes, itemsRes] = await Promise.all([
        api.dashboard.getSummary(),
        api.dashboard.getItems({
          team_id: activeTeamId || undefined,
          provider: providerFilter || undefined,
          metric_type: metricFilter || undefined,
          limit: pageSize,
          offset: page * pageSize,
        }),
      ])
      setSummary(summaryRes)
      setItems(itemsRes.items)
      setTotal(itemsRes.total)
    } catch (err) {
      toast.error(err.data?.detail || 'Failed to fetch dashboard data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [activeTeamId, providerFilter, metricFilter, page])

  const handleSync = async () => {
    if (!activeTeamId || syncing) return
    setSyncing(true)
    const syncToastId = toast.info('Syncing data...', 0)
    try {
      const res = await api.sync.syncTeam(activeTeamId)
      const results = res.results || {}
      let hasErrors = false
      let hasData = false
      const providerLabels = { github: 'GitHub', pypi: 'PyPI', hackernews: 'Hacker News' }
      Object.entries(results).forEach(([provider, result]) => {
        if (!result) return
        if (result.status === 'error') {
          hasErrors = true
          toast.error(`${providerLabels[provider] || provider}: ${result.error || 'Failed'}${result.detail ? ` - ${result.detail}` : ''}`)
        } else if (result.status === 'success') {
          if (result.processed_count > 0) {
            hasData = true
            toast.success(`${providerLabels[provider] || provider}: ${result.processed_count} item(s) synced`)
          } else {
            toast.warning(`${providerLabels[provider] || provider}: No new data`)
          }
        }
      })
      if (!hasErrors && !hasData) {
        toast.warning('Sync completed but no data was retrieved')
      } else if (!hasErrors) {
        toast.success('Sync completed')
      }
      // Dismiss the "Syncing data..." toast
      toast.dismiss(syncToastId)
      fetchData()
    } catch (err) {
      toast.dismiss(syncToastId)
      toast.error(err.data?.detail || 'Sync failed')
    } finally {
      setSyncing(false)
    }
  }

  const handleForbiddenTest = async () => {
    try {
      await api.admin.getRawLogs()
    } catch (err) {
      if (err.status === 403) {
        toast.error('403 Forbidden: Members cannot access raw logs (expected)')
      } else {
        toast.error(err.data?.detail || 'Unexpected error')
      }
    }
  }

  if (loading && !summary) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-3 border-border-primary border-t-accent-primary" />
      </div>
    )
  }

  const providers = [...new Set(items.map(i => i.provider))]
  const metrics = [...new Set(items.map(i => i.metric_type))]

  return (
    <div className="flex-1 overflow-auto">
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-fg-primary">Dashboard</h1>
            <p className="text-fg-muted mt-1">Real-time metrics from GitHub, PyPI, and Hacker News</p>
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            {canManageTeam && activeTeamId && (
              <button onClick={handleSync} className="btn-primary" disabled={loading || syncing}>
                {syncing ? (
                  <svg className="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                  </svg>
                ) : (
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                  </svg>
                )}
                {syncing ? 'Syncing...' : 'Sync Now'}
              </button>
            )}
            {!isAdmin && user?.role === 'Member' && (
              <button onClick={handleForbiddenTest} className="btn-ghost text-xs">
                Test Forbidden Action
              </button>
            )}
          </div>
        </div>

        <KPIGrid data={summary} loading={loading} />

        <MetricsBarChart data={summary} />

        <div className="card">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
            <h2 className="text-lg font-semibold">Processed Items</h2>
            <div className="flex flex-wrap gap-3">
              <select
                value={providerFilter}
                onChange={(e) => { setProviderFilter(e.target.value); setPage(0); }}
                className="input w-auto min-w-[150px]"
              >
                <option value="">All Providers</option>
                {providers.map(p => (
                  <option key={p} value={p}>{PROVIDER_LABELS[p] || p}</option>
                ))}
              </select>
              <select
                value={metricFilter}
                onChange={(e) => { setMetricFilter(e.target.value); setPage(0); }}
                className="input w-auto min-w-[180px]"
              >
                <option value="">All Metrics</option>
                {metrics.map(m => (
                  <option key={m} value={m}>{METRIC_LABELS[m] || m}</option>
                ))}
              </select>
            </div>
          </div>

          {items.length === 0 ? (
            <div className="text-center py-12 text-fg-muted">
              <svg className="w-12 h-12 mx-auto mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <p>No items found. Try syncing or adjusting filters.</p>
            </div>
          ) : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="text-left text-sm text-fg-muted border-b border-border-primary">
                      <th className="pb-3 pr-4 font-medium w-[110px]">Provider</th>
                      <th className="pb-3 pr-4 font-medium w-[160px]">Metric</th>
                      <th className="pb-3 pr-4 font-medium min-w-[200px] max-w-[320px]">Title</th>
                      <th className="pb-3 pr-4 font-medium text-right w-[140px]">Value</th>
                      <th className="pb-3 pr-4 font-medium whitespace-nowrap w-[200px]">Recorded</th>
                      <th className="pb-3 pr-4 font-medium w-[110px]">Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map(item => (
                      <tr key={item.id} className="border-b border-border-primary/50 hover:bg-bg-tertiary/50 transition-colors">
                        <td className="py-3 pr-4">
                          <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-medium"
                                style={{ backgroundColor: `${{ github: '#6e5494', pypi: '#3775a9', hackernews: '#ff6600' }[item.provider]}20`,
                                       color: `${{ github: '#6e5494', pypi: '#3775a9', hackernews: '#ff6600' }[item.provider]}`,
                                       border: `1px solid ${{ github: '#6e5494', pypi: '#3775a9', hackernews: '#ff6600' }[item.provider]}40` }}>
                            {PROVIDER_LABELS[item.provider] || item.provider}
                          </span>
                        </td>
                        <td className="py-3 pr-4 text-sm text-fg-secondary">{METRIC_LABELS[item.metric_type] || item.metric_type}</td>
                        <td className="py-3 pr-4">
                          <p className="text-sm text-fg-primary truncate max-w-xs" title={item.title}>{item.title}</p>
                        </td>
                        <td className="py-3 pr-4 text-right font-mono text-base text-fg-primary whitespace-nowrap">{item.numeric_value?.toLocaleString() || '—'}</td>
                        <td className="py-3 pr-4 text-sm text-fg-muted whitespace-nowrap">
                          {new Date(item.recorded_at).toLocaleString()}
                        </td>
                        <td className="py-3 pr-4">
                          {item.source_url && (
                            <a href={item.source_url} target="_blank" rel="noopener noreferrer"
                               className="text-accent-primary hover:text-accent-primary-hover text-sm font-medium">
                              View Source
                            </a>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {total > pageSize && (
                <div className="flex items-center justify-between mt-6 pt-4 border-t border-border-primary">
                  <p className="text-sm text-fg-muted">
                    Showing {page * pageSize + 1}–{Math.min((page + 1) * pageSize, total)} of {total} items
                  </p>
                  <div className="flex gap-2">
                    <button
                      onClick={() => setPage(p => p - 1)}
                      disabled={page === 0}
                      className="btn-secondary text-sm"
                    >
                      Previous
                    </button>
                    <button
                      onClick={() => setPage(p => p + 1)}
                      disabled={(page + 1) * pageSize >= total}
                      className="btn-secondary text-sm"
                    >
                      Next
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </main>
    </div>
  )
}