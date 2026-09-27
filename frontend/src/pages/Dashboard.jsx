import { useDashboardOverview, useDashboardRouting, useDashboardAiPerformance } from '../hooks/useDashboard'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'

export function Dashboard() {
  const { data: overview, isLoading: overviewLoading } = useDashboardOverview()
  const { data: routing, isLoading: routingLoading } = useDashboardRouting()
  const { data: aiPerf, isLoading: aiPerfLoading } = useDashboardAiPerformance()

  if (overviewLoading) return <LoadingSpinner message="Loading dashboard..." />

  const KPICard = ({ title, value, unit = '', icon, trend }) => (
    <div className="kpi-card">
      <div className="kpi-icon">{icon}</div>
      <div className="kpi-label">{title}</div>
      <div className="kpi-value">{value}{unit}</div>
      {trend && <div className="kpi-trend">{trend}</div>}
    </div>
  )

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="page-subtitle">Real-time ticket routing and performance monitoring</p>
        </div>
      </div>

      {/* KPI Cards Row */}
      <div className="grid-4" style={{ marginBottom: '32px' }}>
        <KPICard
          title="Total Tickets"
          value={overview?.total_tickets || 0}
          icon="🎫"
          trend={`↑ ${overview?.tickets_last_24h || 0} today`}
        />
        <KPICard
          title="Auto-Routed"
          value={(overview?.auto_routing_rate || 0).toFixed(1)}
          unit="%"
          icon="⚡"
          trend={`✓ ${overview?.auto_routed || 0} routed`}
        />
        <KPICard
          title="Pending Review"
          value={overview?.human_review_pending || 0}
          icon="👁️"
          trend={`${overview?.human_review_total || 0} total`}
        />
        <KPICard
          title="Avg Time"
          value={(overview?.avg_processing_latency_ms || 0) / 1000}
          unit="s"
          icon="⏱️"
          trend="Processing"
        />
      </div>

      {/* Charts Row 1 */}
      <div className="grid-2" style={{ marginBottom: '32px' }}>
        {/* Topic Distribution */}
        <div className="card">
          <h3 className="section-title">Topic Distribution</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            {routing?.by_topic && routing.by_topic.length > 0 ? (
              routing.by_topic.map((t, idx) => (
                <div key={t.topic} style={{
                  background: 'var(--bg-primary)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius-md)',
                  padding: '12px',
                  textAlign: 'center'
                }}>
                  <div style={{ fontSize: '24px', fontWeight: '700', color: 'var(--accent-light)' }}>
                    {t.count}
                  </div>
                  <div style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '6px' }}>
                    {t.topic}
                  </div>
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                    {t.percentage.toFixed(1)}%
                  </div>
                </div>
              ))
            ) : (
              <div style={{ gridColumn: '1 / -1', textAlign: 'center', color: 'var(--text-muted)', padding: '24px' }}>
                No data available
              </div>
            )}
          </div>
        </div>

        {/* Urgency Distribution */}
        <div className="card">
          <h3 className="section-title">Urgency Distribution</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px' }}>
            {routing?.by_urgency && routing.by_urgency.length > 0 ? (
              routing.by_urgency.map(u => (
                <div key={u.urgency} style={{
                  background: 'var(--bg-primary)',
                  border: '1px solid var(--border)',
                  borderRadius: 'var(--radius-md)',
                  padding: '12px',
                  textAlign: 'center'
                }}>
                  <div style={{ fontSize: '24px', fontWeight: '700', color: 'var(--warning)' }}>
                    {u.count}
                  </div>
                  <Badge variant="urgency" value={u.urgency} />
                  <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginTop: '4px' }}>
                    {u.percentage.toFixed(1)}%
                  </div>
                </div>
              ))
            ) : (
              <div style={{ gridColumn: '1 / -1', textAlign: 'center', color: 'var(--text-muted)', padding: '24px' }}>
                No data available
              </div>
            )}
          </div>
        </div>
      </div>

      {/* System Metrics Row */}
      <div className="grid-3" style={{ marginBottom: '32px' }}>
        {/* System Health */}
        <div className="card">
          <h3 style={{ fontSize: '13px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '12px' }}>
            Success Rate
          </h3>
          <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--success)', marginBottom: '8px' }}>
            {overview?.auto_routed && overview?.total_tickets
              ? ((overview.auto_routed / overview.total_tickets) * 100).toFixed(1)
              : 0}%
          </div>
          <div className="confidence-bar-wrap">
            <div className="confidence-bar-track">
              <div
                className="confidence-bar-fill high"
                style={{
                  width: `${overview?.auto_routed && overview?.total_tickets
                    ? (overview.auto_routed / overview.total_tickets) * 100
                    : 0}%`
                }}
              />
            </div>
          </div>
        </div>

        {/* AI Confidence */}
        {!aiPerfLoading && (
          <div className="card">
            <h3 style={{ fontSize: '13px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '12px' }}>
              AI Confidence
            </h3>
            <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--accent-light)', marginBottom: '8px' }}>
              {aiPerf ? (aiPerf.avg_combined_confidence * 100).toFixed(1) : '-'}%
            </div>
            <ConfidenceMeter
              value={aiPerf?.avg_combined_confidence || 0}
              showLabel={false}
            />
          </div>
        )}

        {/* Processing Status */}
        <div className="card">
          <h3 style={{ fontSize: '13px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '12px' }}>
            Avg Processing
          </h3>
          <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--warning)', marginBottom: '8px' }}>
            ~{Math.ceil((overview?.avg_processing_latency_ms || 0) / 1000)}s
          </div>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
            24h: <strong>{overview?.tickets_last_24h || 0}</strong> | 7d: <strong>{overview?.tickets_last_7d || 0}</strong>
          </div>
        </div>
      </div>

      {/* Queue Status */}
      <div className="card">
        <h3 className="section-title">Queue Status</h3>
        <div className="grid-4">
          <div style={{ padding: '16px', background: 'var(--info-bg)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Active</div>
            <div style={{ fontSize: '20px', fontWeight: '700', color: 'var(--info)' }}>
              {overview?.total_tickets || 0}
            </div>
          </div>
          <div style={{ padding: '16px', background: 'var(--success-bg)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Routed</div>
            <div style={{ fontSize: '20px', fontWeight: '700', color: 'var(--success)' }}>
              {overview?.auto_routed || 0}
            </div>
          </div>
          <div style={{ padding: '16px', background: 'var(--danger-bg)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Failed</div>
            <div style={{ fontSize: '20px', fontWeight: '700', color: 'var(--danger)' }}>
              {overview?.failed || 0}
            </div>
          </div>
          <div style={{ padding: '16px', background: 'var(--warning-bg)', borderRadius: 'var(--radius-md)', textAlign: 'center' }}>
            <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Pending</div>
            <div style={{ fontSize: '20px', fontWeight: '700', color: 'var(--warning)' }}>
              {overview?.human_review_pending || 0}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
