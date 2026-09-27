import { useParams, useNavigate } from 'react-router-dom'
import { useTicket } from '../hooks/useTickets'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatDate, getRelativeTime } from '../utils/formatters'

export function TicketDetail() {
  const { ticketId } = useParams()
  const navigate = useNavigate()
  const { data, isLoading } = useTicket(ticketId)

  if (isLoading) return <LoadingSpinner message="Loading ticket..." />
  if (!data) return <div className="empty-state"><div className="empty-state-title">Ticket not found</div></div>

  const { ticket, prediction, routing_decision } = data

  return (
    <div className="page-content">
      {/* Back Button */}
      <button className="btn btn-ghost" onClick={() => navigate('/tickets')} style={{ marginBottom: '24px' }}>
        ← Back to Tickets
      </button>

      {/* Ticket Header Card */}
      <div className="card" style={{ marginBottom: '32px', background: 'var(--bg-card)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px' }}>
          <Badge variant="status" value={ticket.status} />
          <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
            {getRelativeTime(new Date(ticket.created_at))}
          </span>
        </div>
        <h1 style={{ fontSize: '24px', fontWeight: '700', marginBottom: '12px', color: 'var(--text-primary)' }}>
          {ticket.subject}
        </h1>
        <p style={{ fontSize: '14px', color: 'var(--text-secondary)', lineHeight: '1.6', marginBottom: '16px' }}>
          {ticket.description}
        </p>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '16px', paddingTop: '16px', borderTop: '1px solid var(--border)' }}>
          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>Requester</div>
            <div style={{ fontWeight: '500' }}>{ticket.requester_email}</div>
          </div>
          <div>
            <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>Channel</div>
            <div style={{ fontWeight: '500', textTransform: 'capitalize' }}>{ticket.channel}</div>
          </div>
        </div>
      </div>

      {/* Two Column Layout */}
      <div className="grid-2" style={{ marginBottom: '32px' }}>
        {/* ML Prediction */}
        {prediction && (
          <div className="card">
            <h3 style={{ fontSize: '14px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '16px' }}>
              🤖 ML Prediction
            </h3>
            <div style={{ display: 'grid', gap: '12px' }}>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Topic</div>
                <Badge variant="topic" value={prediction.topic} />
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Topic Confidence</div>
                <ConfidenceMeter value={prediction.topic_confidence} showLabel={true} size="sm" />
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Urgency</div>
                <Badge variant="urgency" value={prediction.urgency} />
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Urgency Confidence</div>
                <ConfidenceMeter value={prediction.urgency_confidence} showLabel={true} size="sm" />
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Combined Confidence</div>
                <ConfidenceMeter value={prediction.combined_confidence} showLabel={true} size="sm" />
              </div>
            </div>
          </div>
        )}

        {/* Routing Decision */}
        {routing_decision && (
          <div className="card">
            <h3 style={{ fontSize: '14px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '16px' }}>
              ⚡ Routing Decision
            </h3>
            <div style={{ display: 'grid', gap: '12px' }}>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Routing Path</div>
                <Badge variant="status" value={routing_decision.routing_path} />
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Assigned Team</div>
                <div style={{ fontWeight: '500' }}>{routing_decision.assigned_team || 'Not assigned'}</div>
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Priority</div>
                <Badge variant="urgency" value={routing_decision.zendesk_priority} />
              </div>
              <div>
                <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '6px' }}>Reason</div>
                <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>{routing_decision.reason}</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Debug Info */}
      <div className="card" style={{ padding: '12px' }}>
        <details>
          <summary style={{ cursor: 'pointer', fontSize: '12px', color: 'var(--text-muted)', fontWeight: '500' }}>
            Debug Information
          </summary>
          <pre style={{ fontSize: '11px', marginTop: '8px', overflow: 'auto' }}>
            {JSON.stringify({ ticket, prediction, routing_decision }, null, 2)}
          </pre>
        </details>
      </div>
    </div>
  )
}
