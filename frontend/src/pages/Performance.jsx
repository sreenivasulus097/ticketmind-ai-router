import { useDashboardAiPerformance, useDashboardAgentPerformance } from '../hooks/useDashboard'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatCurrency } from '../utils/formatters'

export function Performance() {
  const { data: aiPerf, isLoading: aiLoading } = useDashboardAiPerformance()
  const { data: agentPerf, isLoading: agentLoading } = useDashboardAgentPerformance()

  if (aiLoading || agentLoading) return <LoadingSpinner message="Loading performance metrics..." />

  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Performance Analytics</h2>

      {/* AI Model Metrics */}
      {aiPerf && (
        <div className="card">
          <h3>AI Model Performance</h3>
          <div className="grid grid_2" style={{ marginTop: '1.5rem' }}>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>
                Avg Topic Confidence
              </div>
              <ConfidenceMeter value={aiPerf.avg_topic_confidence} showLabel={true} />
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>
                Avg Urgency Confidence
              </div>
              <ConfidenceMeter value={aiPerf.avg_urgency_confidence} showLabel={true} />
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>
                Avg Combined Confidence
              </div>
              <ConfidenceMeter value={aiPerf.avg_combined_confidence} showLabel={true} />
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px', marginBottom: '0.5rem' }}>
                Model Version
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 'bold' }}>{aiPerf.model_version}</div>
            </div>
          </div>

          <div className="grid grid_4" style={{ marginTop: '1.5rem' }}>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>High Conf Rate</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{aiPerf.high_confidence_rate}%</div>
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Medium Conf Rate</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{aiPerf.medium_confidence_rate}%</div>
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Low Conf Rate</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{aiPerf.low_confidence_rate}%</div>
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Correction Rate</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{aiPerf.human_correction_rate}%</div>
            </div>
          </div>
        </div>
      )}

      {/* Agent Performance */}
      {agentPerf && (
        <div className="card">
          <h3>Agent Workflow Performance</h3>
          <div className="grid grid_4" style={{ marginTop: '1.5rem' }}>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Total Runs</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{agentPerf.total_agent_runs}</div>
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Avg Duration</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{agentPerf.avg_agent_duration_ms.toFixed(0)}ms</div>
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Total Tokens</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{agentPerf.total_llm_tokens.toLocaleString()}</div>
            </div>
            <div>
              <div style={{ color: '#6b7280', fontSize: '12px' }}>Total Cost</div>
              <div style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{formatCurrency(agentPerf.total_llm_cost_usd)}</div>
            </div>
          </div>

          {agentPerf.agent_breakdown?.length > 0 && (
            <div style={{ marginTop: '1.5rem' }}>
              <h4>Agent Breakdown</h4>
              <table style={{ marginTop: '1rem' }}>
                <thead>
                  <tr>
                    <th>Agent</th>
                    <th>Runs</th>
                    <th>Avg Duration</th>
                    <th>Error Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {agentPerf.agent_breakdown.map(agent => (
                    <tr key={agent.agent_name}>
                      <td>{agent.agent_name}</td>
                      <td>{agent.run_count}</td>
                      <td>{agent.avg_duration_ms.toFixed(0)}ms</td>
                      <td style={{ color: agent.error_rate > 10 ? '#ef4444' : '#10b981' }}>
                        {agent.error_rate.toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
