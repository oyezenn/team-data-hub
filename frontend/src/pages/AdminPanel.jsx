import { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { api } from '../api/client'
import { RoleBadge, StatusBadge } from '../components/RoleBadge'
import { useToast } from '../components/Toast'

export function AdminPanel() {
  const { user, isAdmin, canManageTeam, teams, selectedTeamId, setSelectedTeamId } = useAuth()
  const { toast } = useToast()

  const [activeTab, setActiveTab] = useState('sources')
  const [teamSources, setTeamSources] = useState({ tracked_repo: '', tracked_package: '', tracked_keyword: '' })
  const [sourcesLoading, setSourcesLoading] = useState(false)
  const [rawLogs, setRawLogs] = useState([])
  const [logsLoading, setLogsLoading] = useState(false)
  const [logsTotal, setLogsTotal] = useState(0)
  const [logsPage, setLogsPage] = useState(0)
  const [newTeamName, setNewTeamName] = useState('')
  const [creatingTeam, setCreatingTeam] = useState(false)
  const [syncing, setSyncing] = useState(false)

  // Determine the active team ID for Admin
  const activeTeamId = isAdmin ? (selectedTeamId || user?.team_id) : user?.team_id
  const showTeamSelector = isAdmin && teams.length > 0

  useEffect(() => {
    if (activeTeamId) {
      fetchTeamSources()
    }
    if (isAdmin) {
      fetchRawLogs()
    }
  }, [activeTeamId, isAdmin, logsPage])

  const fetchTeamSources = async () => {
    if (!activeTeamId) return
    try {
      const res = await api.admin.updateTeamSources(activeTeamId, {})
      if (res) {
        setTeamSources({
          tracked_repo: res.tracked_repo || '',
          tracked_package: res.tracked_package || '',
          tracked_keyword: res.tracked_keyword || '',
        })
      }
    } catch {}
  }

  const fetchRawLogs = async () => {
    setLogsLoading(true)
    try {
      const res = await api.admin.getRawLogs({
        limit: 50,
        offset: logsPage * 50,
        team_id: activeTeamId || undefined
      })
      setRawLogs(res.logs)
      setLogsTotal(res.total)
    } catch (err) {
      toast.error(err.data?.detail || 'Failed to fetch logs')
    } finally {
      setLogsLoading(false)
    }
  }

  const handleUpdateSources = async () => {
    if (!activeTeamId) return
    setSourcesLoading(true)
    try {
      await api.admin.updateTeamSources(activeTeamId, teamSources)
      toast.success('Sources updated')
    } catch (err) {
      toast.error(err.data?.detail || 'Failed to update sources')
    } finally {
      setSourcesLoading(false)
    }
  }

  const handleSync = async () => {
    if (!activeTeamId || syncing) return
    setSyncing(true)
    const syncToastId = toast.info('Syncing...', 0)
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
      // Dismiss the "Syncing..." toast
      toast.dismiss(syncToastId)
      // Refresh data if on sources tab
      if (activeTab === 'sources') {
        fetchTeamSources()
      }
    } catch (err) {
      toast.dismiss(syncToastId)
      toast.error(err.data?.detail || 'Sync failed')
    } finally {
      setSyncing(false)
    }
  }

  // Build team name lookup from teams list
const getTeamName = (teamId) => {
  const team = teams.find(t => t.id === teamId)
  return team?.name || `${teamId?.slice(0, 8)}…`
}

const handleCreateTeam = async () => {
    if (!newTeamName.trim()) return
    setCreatingTeam(true)
    try {
      await api.admin.createTeam({
        name: newTeamName.trim(),
        org_id: user.org_id,
      })
      toast.success('Team created')
      setNewTeamName('')
    } catch (err) {
      toast.error(err.data?.detail || 'Failed to create team')
    } finally {
      setCreatingTeam(false)
    }
  }

  if (!canManageTeam) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="text-center">
          <svg className="w-16 h-16 mx-auto text-fg-muted/50 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
          </svg>
          <h2 className="text-xl font-semibold text-fg-primary mb-2">Access Denied</h2>
          <p className="text-fg-secondary">Manager or Admin role required</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-auto">
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-fg-primary">Admin Panel</h1>
          <p className="text-fg-muted mt-1">Manage team data sources and view ingestion logs</p>
        </div>

        <div className="border-b border-border-primary">
          <nav className="flex gap-8" aria-label="Admin tabs">
            <button
              onClick={() => setActiveTab('sources')}
              className={`pb-3 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'sources'
                  ? 'border-accent-primary text-fg-primary'
                  : 'border-transparent text-fg-muted hover:text-fg-secondary'
              }`}
            >
              Team Sources
            </button>
            {isAdmin && (
              <button
                onClick={() => { setActiveTab('logs'); fetchRawLogs(); }}
                className={`pb-3 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'logs'
                    ? 'border-accent-primary text-fg-primary'
                    : 'border-transparent text-fg-muted hover:text-fg-secondary'
                }`}
              >
                Raw Logs
              </button>
            )}
            {isAdmin && (
              <button
                onClick={() => setActiveTab('teams')}
                className={`pb-3 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'teams'
                    ? 'border-accent-primary text-fg-primary'
                    : 'border-transparent text-fg-muted hover:text-fg-secondary'
                }`}
              >
                Teams
              </button>
            )}
          </nav>
        </div>

        {activeTab === 'sources' && (
          <div className="card space-y-6">
            <h2 className="text-lg font-semibold">Tracked Sources</h2>
            <p className="text-fg-muted text-sm">
              Configure what this team tracks. Changes take effect on next sync.
            </p>

            {showTeamSelector && (
              <div className="mb-4">
                <label className="block text-sm font-medium text-fg-secondary mb-1">Select Team</label>
                <select
                  value={selectedTeamId || ''}
                  onChange={(e) => setSelectedTeamId(e.target.value || null)}
                  className="input w-auto min-w-[280px] text-sm py-1.5"
                  aria-label="Select team"
                >
                  <option value="">All Teams (Org View)</option>
                  {teams.map(team => (
                    <option key={team.id} value={team.id}>
                      {team.name}
                      {team.tracked_repo && <span> (GitHub: {team.tracked_repo})</span>}
                      {team.tracked_package && <span> (PyPI: {team.tracked_package})</span>}
                      {team.tracked_keyword && <span> (HN: {team.tracked_keyword})</span>}
                    </option>
                  ))}
                </select>
              </div>
            )}

            <div className="grid gap-4 md:grid-cols-3">
              <div>
                <label className="block text-sm font-medium text-fg-secondary mb-1">GitHub Repository</label>
                <input
                  type="text"
                  value={teamSources.tracked_repo}
                  onChange={(e) => setTeamSources({ ...teamSources, tracked_repo: e.target.value })}
                  placeholder="owner/repo (e.g., fastapi/fastapi)"
                  className="input font-mono text-sm"
                />
                <p className="text-xs text-fg-muted mt-1">Public repo for stars & issues</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-fg-secondary mb-1">PyPI Package</label>
                <input
                  type="text"
                  value={teamSources.tracked_package}
                  onChange={(e) => setTeamSources({ ...teamSources, tracked_package: e.target.value })}
                  placeholder="package-name (e.g., fastapi)"
                  className="input font-mono text-sm"
                />
                <p className="text-xs text-fg-muted mt-1">Package for download stats</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-fg-secondary mb-1">Hacker News Keyword</label>
                <input
                  type="text"
                  value={teamSources.tracked_keyword}
                  onChange={(e) => setTeamSources({ ...teamSources, tracked_keyword: e.target.value })}
                  placeholder="keyword (e.g., FastAPI)"
                  className="input font-mono text-sm"
                />
                <p className="text-xs text-fg-muted mt-1">Search term for story mentions</p>
              </div>
            </div>

            <div className="flex gap-3 pt-4 border-t border-border-primary">
              <button onClick={handleUpdateSources} disabled={sourcesLoading || !activeTeamId} className="btn-primary">
                {sourcesLoading ? 'Saving...' : 'Save Sources'}
              </button>
              <button onClick={handleSync} disabled={!activeTeamId || syncing} className="btn-secondary">
                {syncing ? 'Syncing...' : 'Sync Now'}
              </button>
            </div>
          </div>
        )}

        {activeTab === 'logs' && isAdmin && (
          <div className="card">
            <div className="flex items-center justify-between mb-6">
              <h2 className="text-lg font-semibold">Raw Ingestion Logs</h2>
              <span className="text-sm text-fg-muted">{logsTotal} total</span>
            </div>

            {logsLoading ? (
              <div className="space-y-3">
                {[1, 2, 3, 4, 5].map(i => (
                  <div key={i} className="h-16 bg-border-primary/50 rounded animate-pulse" />
                ))}
              </div>
            ) : rawLogs.length === 0 ? (
              <div className="text-center py-12 text-fg-muted">
                <svg className="w-12 h-12 mx-auto mb-4 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p>No ingestion logs found</p>
              </div>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="text-left text-sm text-fg-muted border-b border-border-primary">
                        <th className="pb-3 font-medium">Provider</th>
                        <th className="pb-3 font-medium">Status</th>
                        <th className="pb-3 font-medium">Team</th>
                        <th className="pb-3 font-medium">Fetched At</th>
                        <th className="pb-3 font-medium">Payload Preview</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rawLogs.map(log => (
                        <tr key={log.id} className="border-b border-border-primary/50 hover:bg-bg-tertiary/50">
                          <td className="py-3">
                            <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-xs font-medium"
                                  style={{ backgroundColor: `${{ github: '#6e5494', pypi: '#3775a9', hackernews: '#ff6600' }[log.provider]}20`,
                                         color: `${{ github: '#6e5494', pypi: '#3775a9', hackernews: '#ff6600' }[log.provider]}`,
                                         border: `1px solid ${{ github: '#6e5494', pypi: '#3775a9', hackernews: '#ff6600' }[log.provider]}40` }}>
                              {PROVIDER_LABELS[log.provider] || log.provider}
                            </span>
                          </td>
                          <td className="py-3">
                            <StatusBadge status={log.status} size="sm" />
                          </td>
                          <td className="py-3 text-sm text-fg-secondary font-mono">{getTeamName(log.team_id)}</td>
                          <td className="py-3 text-sm text-fg-muted whitespace-nowrap">
                            {new Date(log.fetched_at).toLocaleString()}
                          </td>
                          <td className="py-3">
                            <pre className="text-xs text-fg-muted font-mono max-h-16 overflow-auto bg-bg-tertiary p-2 rounded">
                              {JSON.stringify(log.raw_payload, null, 2).slice(0, 500)}
                            </pre>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {logsTotal > 50 && (
                  <div className="flex items-center justify-between mt-6 pt-4 border-t border-border-primary">
                    <p className="text-sm text-fg-muted">
                      Page {logsPage + 1} of {Math.ceil(logsTotal / 50)}
                    </p>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setLogsPage(p => { const n = p - 1; fetchRawLogs(); return n; })}
                        disabled={logsPage === 0}
                        className="btn-secondary text-sm"
                      >
                        Previous
                      </button>
                      <button
                        onClick={() => setLogsPage(p => { const n = p + 1; fetchRawLogs(); return n; })}
                        disabled={(logsPage + 1) * 50 >= logsTotal}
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
        )}

        {activeTab === 'teams' && isAdmin && (
          <div className="card space-y-6">
            <h2 className="text-lg font-semibold">Create New Team</h2>
            <div className="flex gap-3 max-w-md">
              <input
                type="text"
                value={newTeamName}
                onChange={(e) => setNewTeamName(e.target.value)}
                placeholder="Team name"
                className="input flex-1"
              />
              <button onClick={handleCreateTeam} disabled={creatingTeam || !newTeamName.trim()} className="btn-primary">
                {creatingTeam ? 'Creating...' : 'Create Team'}
              </button>
            </div>
            <p className="text-xs text-fg-muted">Team will be created in your organisation: {user?.org_id?.slice(0, 8)}…</p>
          </div>
        )}
      </main>
    </div>
  )
}