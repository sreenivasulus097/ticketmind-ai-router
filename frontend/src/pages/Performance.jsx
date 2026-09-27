import { useDashboardAiPerformance, useDashboardAgentPerformance } from '../hooks/useDashboard'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatCurrency } from '../utils/formatters'

export function Performance() {
  const { data: aiPerf, isLoading: aiLoading } = useDashboardAiPerformance()
  const { data: agentPerf, isLoading: agentLoading } = useDashboardAgentPerformance()

  if (aiLoading || agentLoading) return <LoadingSpinner message="Loading performance metrics..." />

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1 className="page-title">Performance Analytics</h1>
          <p className="page-subtitle">AI model and agent workflow performance metrics</p>
        </div>
      </div>

      {/* Section 1: AI Model Performance */}
      {aiPerf && (
        <div>
          <h2 className="section-title">🤖 ML Model Performance</h2>

          {/* Confidence Metrics Grid */}
          <div className="grid-4" style={{ marginBottom: '32px' }}>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase' }}>
                Topic Confidence
              </div>
              <ConfidenceMeter value={aiPerf.avg_topic_confidence} showLabel={true} />
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase' }}>
                Urgency Confidence
              </div>
              <ConfidenceMeter value={aiPerf.avg_urgency_confidence} showLabel={true} />
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase' }}>
                Combined Confidence
              </div>
              <ConfidenceMeter value={aiPerf.avg_combined_confidence} showLabel={true} />
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px', textTransform: 'uppercase' }}>
                Model Version
              </div>
              <div style={{ fontSize: '24px', fontWeight: '700', color: 'var(--accent-light)' }}>
                {aiPerf.model_version}
              </div>
            </div>
          </div>

          {/* Confidence Distribution */}
          <div className="grid-3" style={{ marginBottom: '32px' }}>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>High Confidence</div>
              <div style={{ fontSize: '32px', fontWeight: '700', color: 'var(--success)', marginBottom: '4px' }}>
                {aiPerf.high_confidence_rate}%
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>≥ 85% confidence</div>
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Medium Confidence</div>
              <div style={{ fontSize: '32px', fontWeight: '700', color: 'var(--warning)', marginBottom: '4px' }}>
                {aiPerf.medium_confidence_rate}%
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>60-85% confidence</div>
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Low Confidence</div>
              <div style={{ fontSize: '32px', fontWeight: '700', color: 'var(--danger)', marginBottom: '4px' }}>
                {aiPerf.low_confidence_rate}%
              </div>
              <div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>&lt; 60% confidence</div>
            </div>
          </div>
        </div>
      )}

      {/* Section 2: Agent Workflow Performance */}
      {agentPerf && (
        <div>
          <h2 className="section-title">⚙️ Agent Workflow Performance</h2>

          {/* Summary Metrics */}
          <div className="grid-4" style={{ marginBottom: '32px' }}>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Total Runs</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--accent-light)' }}>
                {agentPerf.total_agent_runs}
              </div>
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Avg Duration</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--info)' }}>
                {(agentPerf.avg_agent_duration_ms / 1000).toFixed(1)}s
              </div>
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Total Tokens</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--accent)' }}>
                {(agentPerf.total_llm_tokens / 1000).toFixed(0)}K
              </div>
            </div>
            <div className="card">
              <div style={{ fontSize: '12px', color: 'var(--text-muted)', marginBottom: '8px' }}>Total Cost</div>
              <div style={{ fontSize: '28px', fontWeight: '700', color: 'var(--success)' }}>
                ${agentPerf.total_llm_cost_usd.toFixed(2)}
              </div>
            </div>
          </div>

          {/* Agent Breakdown Table */}
          {agentPerf.agent_breakdown?.length > 0 && (
            <div className="card" style={{ padding: 0, overflow: 'auto' }}>
              <h3 style={{ padding: '24px 24px 0 24px' }} className="section-title">Agent Breakdown</h3>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Agent Name</th>
                    <th style={{ width: '15%' }}>Runs</th>
                    <th style={{ width: '20%' }}>Avg Duration</th>
                    <th style={{ width: '20%' }}>Error Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {agentPerf.agent_breakdown.map(agent => {
                    let errorColor = 'var(--success)'
                    if (agent.error_rate > 15) errorColor = 'var(--danger)'
                    else if (agent.error_rate > 5) errorColor = 'var(--warning)'

                    return (
                      <tr key={agent.agent_name}>
                        <td style={{ fontWeight: '500' }}>{agent.agent_name}</td>
                        <td>{agent.run_count}</td>
                        <td>{agent.avg_duration_ms.toFixed(0)}ms</td>
                        <td style={{ color: errorColor, fontWeight: '600' }}>
                          {agent.error_rate.toFixed(1)}%
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
