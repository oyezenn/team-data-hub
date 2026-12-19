import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'

const DEMO_ACCOUNTS = [
  { email: 'admin@demo.local', label: 'Admin', role: 'Admin', description: 'Full access to all organisations and teams' },
  { email: 'manager@demo.local', label: 'Manager', role: 'Manager', description: 'Manage own team sources and sync' },
  { email: 'member@demo.local', label: 'Member', role: 'Member', description: 'View own team dashboard only' },
]

export function Login() {
  const { login, googleLogin } = useAuth()
  const { toast } = useToast()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(null)

  const handleDemoLogin = async (email) => {
    setLoading(email)
    try {
      await login(email)
      toast.success('Logged in successfully')
      navigate('/dashboard')
    } catch (err) {
      toast.error(err.data?.detail || 'Login failed')
    } finally {
      setLoading(null)
    }
  }

  const handleGoogleLogin = () => {
    googleLogin()
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-bg-primary">
      <div className="w-full max-w-md">
        <div className="text-center mb-10">
          <svg className="w-16 h-16 mx-auto text-accent-primary mb-4" fill="currentColor" viewBox="0 0 24 24">
            <path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <h1 className="text-3xl font-bold text-fg-primary mb-2">Team Data Hub</h1>
          <p className="text-fg-secondary">Sign in to view your team metrics</p>
        </div>

        <div className="card space-y-6">
          <div>
            <button
              onClick={handleGoogleLogin}
              disabled={loading}
              className="btn-secondary w-full gap-3"
            >
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
              </svg>
              <span>Sign in with Google</span>
            </button>
          </div>

          <div className="relative">
            <div className="absolute inset-0 flex items-center">
              <div className="w-full border-t border-border-primary" />
            </div>
            <div className="relative flex justify-center text-sm">
              <span className="px-4 bg-bg-secondary text-fg-muted">Or continue with demo accounts</span>
            </div>
          </div>

          <div className="grid gap-3">
            {DEMO_ACCOUNTS.map((account) => (
              <button
                key={account.email}
                onClick={() => handleDemoLogin(account.email)}
                disabled={loading}
                className="btn-secondary w-full justify-start gap-4 p-4 hover:bg-border-primary transition-colors"
              >
                <div className="w-10 h-10 rounded-lg flex items-center justify-center text-sm font-bold text-bg-primary"
                     style={{ backgroundColor: account.role === 'Admin' ? '#ef4444' : account.role === 'Manager' ? '#f59e0b' : '#3b82f6' }}>
                  {account.label[0]}
                </div>
                <div className="flex-1 text-left">
                  <p className="font-medium text-fg-primary">{account.label}</p>
                  <p className="text-xs text-fg-muted">{account.description}</p>
                </div>
                <span className="text-xs text-fg-muted">{account.email}</span>
              </button>
            ))}
          </div>

          <p className="text-xs text-fg-muted text-center">
            Demo accounts require <code className="px-1.5 py-0.5 bg-bg-tertiary rounded font-mono">ENABLE_DEMO_AUTH=true</code>
          </p>
        </div>
      </div>
    </div>
  )
}