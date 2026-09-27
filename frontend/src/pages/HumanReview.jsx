import { useState } from 'react'
import { useReviews } from '../hooks/useReviews'
import { reviewService } from '../services/reviewService'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'

const REVIEW_STATUSES = ['pending', 'approved', 'modified', 'rejected']

export function HumanReview() {
  const [status, setStatus] = useState('pending')
  const [page, setPage] = useState(1)
  const [modifyingId, setModifyingId] = useState(null)
  const [modifyTeam, setModifyTeam] = useState('')

  const { data, isLoading, refetch } = useReviews(status, page)
  const reviews = data?.reviews || []
  const total = data?.total || 0

  const handleAction = async (reviewId, action, team = null) => {
    try {
      if (action === 'approve') {
        await reviewService.approveReview(reviewId, 'admin', 'Approved')
      } else if (action === 'modify') {
        await reviewService.modifyReview(reviewId, 'admin', team, null, null, 'Modified by admin')
      } else if (action === 'reject') {
        await reviewService.rejectReview(reviewId, 'admin', 'Rejected')
      }
      refetch()
      setModifyingId(null)
      setModifyTeam('')
    } catch (error) {
      console.error('Error:', error)
    }
  }

  if (isLoading) return <LoadingSpinner message="Loading reviews..." />

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1 className="page-title">Human Review Queue</h1>
          <p className="page-subtitle">Review and classify tickets that need human input</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="tabs">
        {REVIEW_STATUSES.map(s => (
          <button
            key={s}
            className={`tab ${status === s ? 'active' : ''}`}
            onClick={() => { setStatus(s); setPage(1) }}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)}
            {s === status && <span style={{ marginLeft: '6px' }}>({total})</span>}
          </button>
        ))}
      </div>

      {/* Review Cards */}
      {reviews.length > 0 ? (
        <div style={{ display: 'grid', gap: '16px' }}>
          {reviews.map(review => (
            <div key={review.id} className="card">
              {/* Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '16px', paddingBottom: '16px', borderBottom: '1px solid var(--border)' }}>
                <div>
                  <h3 style={{ fontSize: '16px', fontWeight: '600', color: 'var(--text-primary)', marginBottom: '4px' }}>
                    Ticket {review.ticket_id.substring(0, 8).toUpperCase()}
                  </h3>
                  <p style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                    Created {new Date(review.created_at).toLocaleDateString()}
                  </p>
                </div>
                <Badge variant="status" value={review.status} />
              </div>

              {/* ML Prediction vs Recommendation */}
              <div className="grid-2" style={{ marginBottom: '16px', gap: '16px' }}>
                {/* ML Prediction */}
                <div style={{ background: 'var(--bg-primary)', padding: '12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border)' }}>
                  <h4 style={{ fontSize: '12px', color: 'var(--text-muted)', textTransform: 'uppercase', marginBottom: '8px' }}>
                    🤖 ML Prediction
                  </h4>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '2px' }}>Topic</div>
                      <Badge variant="topic" value={review.ml_topic} size="sm" />
                    </div>
                    <div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '2px' }}>Urgency</div>
                      <Badge variant="urgency" value={review.ml_urgency} size="sm" />
                    </div>
                    <div>
                      <div style={{ fontSize: '11px', color: 'var(--text-muted)', marginBottom: '2px' }}>Confidence</div>
                      <ConfidenceMeter value={review.ml_confidence} showLabel={true} size="sm" />
                    </div>
                  </div>
                </div>

                {/* Review Reason */}
                <div style={{ background: 'var(--warning-bg)', padding: '12px', borderRadius: 'var(--radius-md)', border: `1px solid var(--warning)` }}>
                  <h4 style={{ fontSize: '12px', color: 'var(--warning)', textTransform: 'uppercase', marginBottom: '8px' }}>
                    ⚠️ Why Review Needed
                  </h4>
                  <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                    {review.reason_for_review || 'No reason provided'}
                  </p>
                </div>
              </div>

              {/* Action Buttons - Only for Pending */}
              {status === 'pending' && (
                <>
                  {modifyingId === review.id ? (
                    <div style={{ background: 'var(--bg-primary)', padding: '12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--border)', marginBottom: '12px' }}>
                      <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
                        Assign Team
                      </label>
                      <input
                        type="text"
                        placeholder="Enter team name..."
                        value={modifyTeam}
                        onChange={(e) => setModifyTeam(e.target.value)}
                        style={{ marginBottom: '8px' }}
                      />
                      <div style={{ display: 'flex', gap: '8px' }}>
                        <button
                          className="btn btn-success"
                          onClick={() => handleAction(review.id, 'modify', modifyTeam)}
                        >
                          ✓ Confirm
                        </button>
                        <button
                          className="btn btn-ghost"
                          onClick={() => {
                            setModifyingId(null)
                            setModifyTeam('')
                          }}
                        >
                          ✕ Cancel
                        </button>
                      </div>
                    </div>
                  ) : null}

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      className="btn btn-success"
                      onClick={() => handleAction(review.id, 'approve')}
                    >
                      ✓ Approve
                    </button>
                    <button
                      className="btn btn-warning"
                      onClick={() => setModifyingId(review.id)}
                    >
                      ✎ Modify
                    </button>
                    <button
                      className="btn btn-danger"
                      onClick={() => handleAction(review.id, 'reject')}
                    >
                      ✕ Reject
                    </button>
                  </div>
                </>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-state-icon">✓</div>
          <div className="empty-state-title">No reviews in {status} queue</div>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
            Great job! All tickets in this category have been processed.
          </p>
        </div>
      )}
    </div>
  )
}
