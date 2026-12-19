export function RoleBadge({ role, size = 'md' }) {
  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-0.5 text-xs',
    lg: 'px-3 py-1 text-sm',
  }

  const variants = {
    Admin: 'badge-admin',
    Manager: 'badge-manager',
    Member: 'badge-member',
  }

  return (
    <span className={`inline-flex items-center ${sizes[size]} ${variants[role] || 'badge'}`}>
      {role}
    </span>
  )
}

export function StatusBadge({ status, size = 'md' }) {
  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-0.5 text-xs',
    lg: 'px-3 py-1 text-sm',
  }

  const variants = {
    success: 'badge-success',
    error: 'badge-error',
    pending: 'badge-pending',
  }

  return (
    <span className={`inline-flex items-center ${sizes[size]} ${variants[status] || 'badge'}`}>
      {status}
    </span>
  )
}