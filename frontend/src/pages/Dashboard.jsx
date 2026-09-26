import { useDashboardOverview, useDashboardRouting, useDashboardAiPerformance, useDashboardAgentPerformance } from '../hooks/useDashboard'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatConfidence } from '../utils/formatters'

export function Dashboard() {
  const { data: overview, isLoading: overviewLoading } = useDashboardOverview()
  const { data: routing, isLoading: routingLoading } = useDashboardRouting()
  const { data: aiPerf, isLoading: aiPerfLoading } = useDashboardAiPerformance()

  if (overviewLoading) return <LoadingSpinner message="Loading dashboard..." />

  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Dashboard</h2>

      {/* KPI Cards */}
      <div className="grid grid-4" style={{ marginBottom: '2rem' }}>
        <div className="card">
          <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>Total Tickets</div>
          <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>{overview?.total_tickets}</div>
        </div>
        <div className="card">
          <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>Auto-Routed %</div>
          <div style={{ fontSize: '2rem', fontWeight: 'bold' }}>{overview?.auto_routing_rate}%</div>
        </div>
        <div className="card">
          <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>Pending Review</div>
          <div style={{ fontSize: '2rem', fontWeight: 'bold', color: overview?.human_review_pending > 10 ? '#ef4444' : '#10b981' }}>
            {overview?.human_review_pending}
          </div>
        </div>
        <div className="card">
          <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>Avg Latency</div>
          <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{overview?.avg_processing_latency_ms}ms</div>
        </div>
      </div>

      {/* Charts */}
      {routing && !routingLoading && (
        <div className="grid grid-2" style={{ marginBottom: '2rem' }}>
          <div className="card">
            <h3>By Topic</h3>
            {routing.by_topic?.map(t => (
              <div key={t.topic} style={{ marginTop: '0.75rem', fontSize: '13px' }}>
                <div className="flex-between">
                  <span>{t.topic}</span>
                  <span>{t.count}</span>
                </div>
                <ConfidenceMeter value={t.percentage / 100} showLabel={false} size="sm" />
              </div>
            ))}
          </div>

          <div className="card">
            <h3>By Urgency</h3>
            {routing.by_urgency?.map(u => (
              <div key={u.urgency} style={{ marginTop: '0.75rem', fontSize: '13px' }}>
                <div className="flex-between">
                  <span>{u.urgency}</span>
                  <span>{u.count}</span>
                </div>
                <ConfidenceMeter value={u.percentage / 100} showLabel={false} size="sm" />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* AI Performance */}
      {aiPerf && !aiPerfLoading && (
        <div className="card">
          <h3>AI Model Performance</h3>
          <div className="grid grid_2" style={{ marginTop: '1rem', gap: '1rem' }}>
            <div>
              <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '0.5rem' }}>Avg Combined Confidence</div>
              <ConfidenceMeter value={aiPerf.avg_combined_confidence} showLabel={true} />
            </div>
            <div>
              <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '0.5rem' }}>High Confidence Rate</div>
              <div style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>{aiPerf.high_confidence_rate.toFixed(1)}%</div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
