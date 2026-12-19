import { useAuth } from '../context/AuthContext'
import { RoleBadge } from './RoleBadge'
import { useToast } from './Toast'

export function Header() {
  const { user, logout, isAdmin, teams, selectedTeamId, setSelectedTeamId, refresh, teamsLoading } = useAuth()
  const { toast } = useToast()

  const handleLogout = async () => {
    try {
      await logout()
      toast.success('Logged out successfully')
    } catch {
      toast.error('Failed to logout')
    }
  }

  const handleTeamChange = async (teamId) => {
    setSelectedTeamId(teamId || null)
    await refresh()
  }

  if (!user) return null

  return (
    <header className="sticky top-0 z-40 bg-bg-secondary/80 backdrop-blur-sm border-b border-border-primary">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center gap-8">
            <a href="/dashboard" className="flex items-center gap-2 text-fg-primary hover:text-accent-primary transition-colors">
              <svg className="w-8 h-8 text-accent-primary" fill="currentColor" viewBox="0 0 24 24">
                <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              <span className="font-semibold text-lg">Team Data Hub</span>
            </a>

            <nav className="hidden md:flex items-center gap-6">
              <a href="/dashboard" className="text-sm text-fg-secondary hover:text-fg-primary transition-colors">Dashboard</a>
              {isAdmin && <a href="/admin" className="text-sm text-fg-secondary hover:text-fg-primary transition-colors">Admin</a>}
            </nav>
          </div>

          <div className="flex items-center gap-4">
            <div className="hidden sm:block text-right">
              <p className="text-sm font-medium text-fg-primary">{user.full_name}</p>
              <p className="text-xs text-fg-muted">{user.email}</p>
            </div>
            <div className="flex items-center gap-2">
              <RoleBadge role={user.role} size="sm" />
              {isAdmin && (
                <select
                  value={selectedTeamId || ''}
                  onChange={(e) => handleTeamChange(e.target.value)}
                  className="input w-auto min-w-[180px] text-sm py-1.5"
                  disabled={teamsLoading}
                  aria-label="Select team"
                >
                  <option value="">All Teams (Org View)</option>
                  {teams.map(team => (
                    <option key={team.id} value={team.id}>
                      {team.name}
                    </option>
                  ))}
                </select>
              )}
              <button
                onClick={handleLogout}
                className="btn-ghost text-sm"
                title="Logout"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                </svg>
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          </div>
        </div>

        <div className="hidden sm:flex items-center justify-between px-4 py-2 border-t border-border-primary">
          <div className="flex items-center gap-4 text-sm text-fg-secondary">
            <span className="flex items-center gap-1">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
              </svg>
              {user.org_name || 'Unknown Org'}
            </span>
            {selectedTeamId && teams.length > 0 && (
              <span className="flex items-center gap-1">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
                {teams.find(t => t.id === selectedTeamId)?.name || user.team_name}
              </span>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}