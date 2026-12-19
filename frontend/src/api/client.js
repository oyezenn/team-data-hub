const API_BASE = '/api'

function normalizeErrorMessage(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map(d => d?.msg ?? JSON.stringify(d)).join('; ')
  }
  if (detail && typeof detail === 'object') {
    return detail.msg ?? JSON.stringify(detail)
  }
  return 'Unknown error'
}

async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`
  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    credentials: 'include',
    ...options,
  }

  if (options.body && typeof options.body === 'object') {
    config.body = JSON.stringify(options.body)
  }

  const response = await fetch(url, config)

  if (response.status === 204) {
    return null
  }

  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    const error = new Error(normalizeErrorMessage(data.detail))
    error.status = response.status
    error.data = data
    throw error
  }

  return data
}

export const api = {
  auth: {
    demoLogin: (email) => request('/auth/demo-login', { method: 'POST', body: { email } }),
    me: () => request('/auth/me'),
    logout: () => request('/auth/logout', { method: 'POST' }),
    googleLogin: () => { window.location.href = '/api/auth/google/login' },
    checkSession: () => request('/auth/session'),
  },

  dashboard: {
    getItems: (params = {}) => {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          searchParams.append(key, value)
        }
      })
      return request(`/dashboard/items?${searchParams.toString()}`)
    },
    getSummary: () => request('/dashboard/summary'),
  },

  admin: {
    createTeam: (data) => request('/teams', { method: 'POST', body: data }),
    updateTeamSources: (teamId, data) => request(`/teams/${teamId}/sources`, { method: 'PUT', body: data }),
    updateUserRole: (userId, role) => request(`/users/${userId}/role`, { method: 'PATCH', body: { role } }),
    getRawLogs: (params = {}) => {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          searchParams.append(key, value)
        }
      })
      return request(`/raw-logs?${searchParams.toString()}`)
    },
    getTeams: () => request('/teams'),
  },

  sync: {
    syncTeam: (teamId) => request(`/sync/team/${teamId}`, { method: 'POST' }),
    scheduledSync: (teamId) => request('/sync/scheduled', { method: 'POST', body: teamId ? { team_id: teamId } : {} }),
  },
}