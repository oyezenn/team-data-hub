import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts'

const PROVIDER_COLORS = {
  github: '#6e5494',
  pypi: '#3775a9',
  hackernews: '#ff6600',
}

const PROVIDER_LABELS = {
  github: 'GitHub',
  pypi: 'PyPI',
  hackernews: 'Hacker News',
}

const METRIC_LABELS = {
  stars: 'Stars',
  open_issues: 'Open Issues',
  downloads_last_week: 'Downloads (Week)',
  hn_points: 'HN Points',
}

export function MetricsBarChart({ data }) {
  if (!data?.teams?.length) {
    return (
      <div className="card h-64 flex items-center justify-center">
        <p className="text-fg-muted">No data available. Click "Sync Now" to fetch metrics.</p>
      </div>
    )
  }

  // Build one row per (team, provider, metric) for proper grouping
  const chartData = data.teams.flatMap(team =>
    team.providers.flatMap(provider =>
      Object.entries(provider.latest_metrics || {}).map(([metric, value]) => ({
        team: team.team_name,
        provider: provider.provider,
        metric,
        value: Number(value),
        label: `${PROVIDER_LABELS[provider.provider] || provider.provider} — ${METRIC_LABELS[metric] || metric}`,
      }))
    )
  )

  if (!chartData.length) {
    return (
      <div className="card h-64 flex items-center justify-center">
        <p className="text-fg-muted">No metrics to display.</p>
      </div>
    )
  }

  // Use log scale for X-axis to handle 6 orders of magnitude
  const maxValue = Math.max(...chartData.map(d => d.value))
  const useLogScale = maxValue > 100000

  return (
    <div className="card">
      <h3 className="text-lg font-semibold mb-4">Metrics Comparison</h3>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={chartData}
            layout="vertical"
            margin={{ top: 10, right: 120, left: 10, bottom: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#27272a" vertical={false} />
            <XAxis
              type={useLogScale ? 'log' : 'number'}
              tick={{ fill: '#71717a', fontSize: 11 }}
              axisLine={{ stroke: '#27272a' }}
              tickLine={false}
              tickFormatter={useLogScale ? (v) => {
                if (v >= 1e9) return `${(v / 1e9).toFixed(1)}B`
                if (v >= 1e6) return `${(v / 1e6).toFixed(1)}M`
                if (v >= 1e3) return `${(v / 1e3).toFixed(1)}K`
                return String(v)
              } : (v) => v.toLocaleString()}
              interval={0}
              ticks={useLogScale ? [1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000, 1000000000] : undefined}
            />
            <YAxis
              type="category"
              dataKey="label"
              tick={{ fill: '#d4d4d8', fontSize: 12, fontWeight: 500 }}
              axisLine={false}
              tickLine={false}
              width={220}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#131314',
                border: '1px solid #27272a',
                borderRadius: '8px',
                boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.4)',
              }}
              labelStyle={{ color: '#fafafa' }}
              formatter={(value, name) => [value.toLocaleString(), name]}
              labelFormatter={(label) => label}
            />
            <Legend
              layout="vertical"
              align="right"
              verticalAlign="middle"
              iconType="circle"
              iconSize={10}
              formatter={(name) => PROVIDER_LABELS[name] || name}
            />
            <Bar
              dataKey="value"
              name="provider"
              radius={[0, 4, 4, 0]}
              layout="vertical"
            >
              {chartData.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={PROVIDER_COLORS[entry.provider] || '#71717a'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export function KPIGrid({ data, loading }) {
  if (loading) {
    return (
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map(i => (
          <div key={i} className="card animate-pulse">
            <div className="h-4 bg-border-primary rounded w-3/4 mb-2" />
            <div className="h-8 bg-border-primary rounded w-1/2" />
          </div>
        ))}
      </div>
    )
  }

  if (!data?.teams?.length) {
    const kpis = [
      { label: 'Total Items', value: '0', icon: '📊' },
      { label: 'GitHub Stars (avg)', value: '0', icon: '⭐' },
      { label: 'PyPI Downloads (week)', value: '0', icon: '📦' },
      { label: 'HN Points (avg)', value: '0', icon: '🔥' },
    ]

    return (
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi, i) => (
          <div key={i} className="card group">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-fg-muted text-sm mb-1">{kpi.label}</p>
                <p className="text-2xl font-bold text-fg-primary">{kpi.value}</p>
              </div>
              <span className="text-3xl opacity-50 group-hover:opacity-100 transition-opacity">{kpi.icon}</span>
            </div>
          </div>
        ))}
      </div>
    )
  }

  const allProviders = data.teams.flatMap(t => t.providers)
  const totalItems = allProviders.reduce((sum, p) => sum + p.item_count, 0)
  const providerCounts = allProviders.reduce((acc, p) => {
    acc[p.provider] = (acc[p.provider] || 0) + p.item_count
    return acc
  }, {})

  const latestMetrics = allProviders.flatMap(p => Object.entries(p.latest_metrics || {}))
  const avgStars = latestMetrics
    .filter(([k]) => k === 'stars')
    .reduce((sum, [, v]) => sum + (v || 0), 0)
  const starCount = latestMetrics.filter(([k]) => k === 'stars').length
  const avgStarsDisplay = starCount ? Math.round(avgStars / starCount) : 0

  const latestDownloads = latestMetrics
    .filter(([k]) => k === 'downloads_last_week')
    .reduce((sum, [, v]) => sum + (v || 0), 0)

  const latestHNPoints = latestMetrics
    .filter(([k]) => k === 'hn_points')
    .reduce((sum, [, v]) => sum + (v || 0), 0)
  const hnCount = latestMetrics.filter(([k]) => k === 'hn_points').length
  const avgHNPoints = hnCount ? Math.round(latestHNPoints / hnCount) : 0

  const kpis = [
    { label: 'Total Items', value: totalItems.toLocaleString(), icon: '📊' },
    { label: 'GitHub Stars (avg)', value: avgStarsDisplay.toLocaleString(), icon: '⭐' },
    { label: 'PyPI Downloads (week)', value: latestDownloads.toLocaleString(), icon: '📦' },
    { label: 'HN Points (avg)', value: avgHNPoints.toLocaleString(), icon: '🔥' },
  ]

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {kpis.map((kpi, i) => (
        <div key={i} className="card group">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-fg-muted text-sm mb-1">{kpi.label}</p>
              <p className="text-2xl font-bold text-fg-primary">{kpi.value}</p>
            </div>
            <span className="text-3xl opacity-50 group-hover:opacity-100 transition-opacity">{kpi.icon}</span>
          </div>
        </div>
      ))}
    </div>
  )
}