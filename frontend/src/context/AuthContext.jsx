import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { api } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [teams, setTeams] = useState([])
  const [selectedTeamId, setSelectedTeamId] = useState(null)
  const [teamsLoading, setTeamsLoading] = useState(false)

  const fetchUser = useCallback(async () => {
    try {
      const data = await api.auth.me()
      setUser(data)

      // If user is Admin and has no team_id but has teams, select the first team
      if (data.role === 'Admin' && !data.team_id) {
        const teamsData = await api.admin.getTeams()
        setTeams(teamsData.teams || [])
        if (teamsData.teams?.length > 0) {
          setSelectedTeamId(teamsData.teams[0].id)
        }
      } else if (data.role === 'Admin') {
        const teamsData = await api.admin.getTeams()
        setTeams(teamsData.teams || [])
        setSelectedTeamId(data.team_id || (teamsData.teams?.[0]?.id || null))
      }
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchUser()
  }, [fetchUser])

  const fetchTeams = useCallback(async () => {
    if (!user || user.role !== 'Admin') return
    try {
      setTeamsLoading(true)
      const data = await api.admin.getTeams()
      setTeams(data.teams || [])
      if (data.teams?.length > 0 && !selectedTeamId) {
        setSelectedTeamId(data.teams[0].id)
      }
    } catch (err) {
      console.error('Failed to fetch teams:', err)
    } finally {
      setTeamsLoading(false)
    }
  }, [user, selectedTeamId])

  useEffect(() => {
    fetchTeams()
  }, [fetchTeams])

  const login = async (email) => {
    const data = await api.auth.demoLogin(email)
    setUser(data.user)
    return data.user
  }

  const logout = async () => {
    await api.auth.logout()
    setUser(null)
    setTeams([])
    setSelectedTeamId(null)
  }

  const googleLogin = () => {
    api.auth.googleLogin()
  }

  const value = {
    user,
    loading,
    login,
    logout,
    googleLogin,
    refresh: fetchUser,
    isAdmin: user?.role === 'Admin',
    isManager: user?.role === 'Manager',
    isMember: user?.role === 'Member',
    canManageTeam: user?.role === 'Admin' || user?.role === 'Manager',
    canAccessAdmin: user?.role === 'Admin',
    teams,
    teamsLoading,
    selectedTeamId,
    setSelectedTeamId,
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}