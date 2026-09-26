import { useParams, useNavigate } from 'react-router-dom'
import { useTicket } from '../hooks/useTickets'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatDate } from '../utils/formatters'

export function TicketDetail() {
  const { ticketId } = useParams()
  const navigate = useNavigate()
  const { data, isLoading } = useTicket(ticketId)

  if (isLoading) return <LoadingSpinner message="Loading ticket..." />
  if (!data) return <div className="card">Ticket not found</div>

  const { ticket, prediction, routing_decision, human_review } = data

  return (
    <div>
      <button onClick={() => navigate('/tickets')} style={{ marginBottom: '1.5rem' }}>
        ← Back to Tickets
      </button>

      {/* Ticket Info */}
      <div className="card">
        <h2>{ticket.subject}</h2>
        <p style={{ color: '#6b7280', margin: '1rem 0' }}>{ticket.description}</p>
        <div className="grid grid_2" style={{ marginTop: '1rem', fontSize: '13px' }}>
          <div><strong>Requester:</strong> {ticket.requester_email}</div>
          <div><strong>Status:</strong> <Badge variant="status" value={ticket.status} size="sm" /></div>
          <div><strong>Created:</strong> {formatDate(ticket.created_at)}</div>
          <div><strong>Channel:</strong> {ticket.channel}</div>
        </div>
      </div>

      {/* ML Prediction */}
      {prediction && (
        <div className="card">
          <h3>ML Prediction</h3>
          <div className="grid grid_2" style={{ marginTop: '1rem' }}>
            <div>
              <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '0.5rem' }}>Topic</div>
              <Badge variant="topic" value={prediction.topic} />
              <ConfidenceMeter value={prediction.topic_confidence} showLabel={true} size="sm" />
            </div>
            <div>
              <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '0.5rem' }}>Urgency</div>
              <Badge variant="urgency" value={prediction.urgency} />
              <ConfidenceMeter value={prediction.urgency_confidence} showLabel={true} size="sm" />
            </div>
          </div>
          <div style={{ marginTop: '1rem' }}>
            <strong>Combined Confidence:</strong>
            <ConfidenceMeter value={prediction.combined_confidence} showLabel={true} />
          </div>
          <div style={{ fontSize: '12px', color: '#6b7280', marginTop: '0.75rem' }}>
            Model: {prediction.model_version}
          </div>
        </div>
      )}

      {/* Routing Decision */}
      {routing_decision && (
        <div className="card">
          <h3>Routing Decision</h3>
          <div className="grid grid_2" style={{ marginTop: '1rem', fontSize: '13px' }}>
            <div><strong>Team:</strong> {routing_decision.assigned_team}</div>
            <div><strong>Priority:</strong> <Badge variant="status" value={routing_decision.zendesk_priority} size="sm" /></div>
            <div><strong>Topic:</strong> <Badge variant="topic" value={routing_decision.topic_final} size="sm" /></div>
            <div><strong>Urgency:</strong> <Badge variant="urgency" value={routing_decision.urgency_final} size="sm" /></div>
          </div>
          <p style={{ marginTop: '1rem', color: '#6b7280' }}><strong>Reason:</strong> {routing_decision.reason}</p>
        </div>
      )}

      {/* Human Review */}
      {human_review && (
        <div className="card" style={{ backgroundColor: '#fef3c7', borderColor: '#fcd34d' }}>
          <h3 style={{ color: '#92400e' }}>Human Review Required</h3>
          <p style={{ color: '#78350f', marginTop: '0.5rem' }}>{human_review.reason_for_review}</p>
          <button onClick={() => navigate(`/reviews`)} style={{ marginTop: '1rem' }}>
            View Review
          </button>
        </div>
      )}
    </div>
  )
}
