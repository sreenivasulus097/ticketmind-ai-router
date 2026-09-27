import { useQuery } from '@tanstack/react-query'
import api from '../services/api'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'

export function RoutingRules() {
  const { data: routingData, isLoading } = useQuery({
    queryKey: ['routing-rules'],
    queryFn: async () => {
      const { data } = await api.get('/api/v1/dashboard/rules')
      return data
    }
  })

  if (isLoading) return <LoadingSpinner message="Loading rules..." />

  const rules = routingData?.routing_rules || []

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1 className="page-title">Routing Rules</h1>
          <p className="page-subtitle">Configure how tickets are automatically assigned to teams</p>
        </div>
      </div>

      {/* Rules Info Card */}
      <div className="card" style={{ marginBottom: '24px', padding: '12px' }}>
        <div style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: '1.6' }}>
          <strong>ℹ️ How it works:</strong> Routing rules are evaluated in priority order. The first rule that matches determines the assigned team. Rules can be based on topic, urgency, or combinations.
        </div>
      </div>

      {/* Rules Table */}
      {rules.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'auto' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '8%' }}>Priority</th>
                <th style={{ width: '15%' }}>Rule Name</th>
                <th style={{ width: '15%' }}>Topic</th>
                <th style={{ width: '15%' }}>Urgency</th>
                <th style={{ width: '20%' }}>Assigned Team</th>
                <th style={{ width: '12%' }}>Priority</th>
                <th style={{ width: '10%' }}>Active</th>
              </tr>
            </thead>
            <tbody>
              {rules.map((rule, idx) => (
                <tr key={rule.id}>
                  <td>
                    <span style={{ fontSize: '12px', fontWeight: '600', color: 'var(--accent-light)' }}>
                      {idx + 1}
                    </span>
                  </td>
                  <td style={{ fontWeight: '500' }}>{rule.name || `Rule ${idx + 1}`}</td>
                  <td>
                    {rule.topic ? (
                      <Badge variant="topic" value={rule.topic} size="sm" />
                    ) : (
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Any</span>
                    )}
                  </td>
                  <td>
                    {rule.urgency ? (
                      <Badge variant="urgency" value={rule.urgency} size="sm" />
                    ) : (
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>Any</span>
                    )}
                  </td>
                  <td style={{ fontWeight: '500' }}>{rule.assigned_team || rule.assigned_group_id}</td>
                  <td>
                    <Badge variant="urgency" value={rule.zendesk_priority} size="sm" />
                  </td>
                  <td>
                    <span style={{
                      display: 'inline-flex',
                      width: '20px',
                      height: '20px',
                      borderRadius: '50%',
                      alignItems: 'center',
                      justifyContent: 'center',
                      background: 'var(--success-bg)',
                      color: 'var(--success)',
                      fontSize: '12px',
                      fontWeight: '600'
                    }}>
                      ✓
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-state-icon">⚙️</div>
          <div className="empty-state-title">No routing rules configured</div>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
            Rules will appear here once configured in your system
          </p>
        </div>
      )}
    </div>
  )
}
