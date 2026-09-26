import { useState } from 'react'
import { useReviews } from '../hooks/useReviews'
import { reviewService } from '../services/reviewService'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { REVIEW_STATUSES } from '../utils/constants'

export function HumanReview() {
  const [status, setStatus] = useState('pending')
  const [page, setPage] = useState(1)
  const { data, isLoading, refetch } = useReviews(status, page)
  const [modifyId, setModifyId] = useState(null)
  const [modifyTeam, setModifyTeam] = useState('')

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
      setModifyId(null)
    } catch (error) {
      console.error('Error:', error)
    }
  }

  if (isLoading) return <LoadingSpinner message="Loading reviews..." />

  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Human Review Queue</h2>

      {/* Tab Bar */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', borderBottom: '1px solid #e5e7eb' }}>
        {REVIEW_STATUSES.map(s => (
          <button
            key={s}
            onClick={() => { setStatus(s); setPage(1) }}
            style={{
              border: 'none',
              padding: '0.75rem 1rem',
              color: status === s ? '#3b82f6' : '#6b7280',
              borderBottom: status === s ? '2px solid #3b82f6' : 'none',
              backgroundColor: 'transparent',
              cursor: 'pointer',
              fontWeight: status === s ? '600' : '400'
            }}
          >
            {s.charAt(0).toUpperCase() + s.slice(1)} ({total})
          </button>
        ))}
      </div>

      {/* Reviews List */}
      {reviews.length > 0 ? (
        <div style={{ display: 'grid', gap: '1rem' }}>
          {reviews.map(review => (
            <div key={review.id} className="card">
              <div className="flex-between" style={{ marginBottom: '1rem' }}>
                <div>
                  <h3 style={{ marginBottom: '0.5rem' }}>Ticket {review.ticket_id.substring(0, 8)}</h3>
                  <p style={{ fontSize: '13px', color: '#6b7280' }}>{review.reason_for_review}</p>
                </div>
                <Badge variant="status" value={review.status} />
              </div>

              <div className="grid grid_2" style={{ marginBottom: '1rem', fontSize: '13px' }}>
                <div>
                  <strong>ML Topic:</strong> <Badge variant="topic" value={review.ml_topic} size="sm" />
                </div>
                <div>
                  <strong>ML Urgency:</strong> <Badge variant="urgency" value={review.ml_urgency} size="sm" />
                </div>
              </div>

              <div style={{ marginBottom: '1rem' }}>
                <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '0.5rem' }}>
                  ML Confidence: {(review.ml_confidence * 100).toFixed(1)}%
                </div>
                <ConfidenceMeter value={review.ml_confidence} showLabel={false} size="sm" />
              </div>

              {status === 'pending' && (
                <div className="flex" style={{ gap: '0.5rem' }}>
                  <button onClick={() => handleAction(review.id, 'approve')}>
                    Approve
                  </button>
                  <button onClick={() => setModifyId(review.id)} style={{ backgroundColor: '#f97316' }}>
                    Modify
                  </button>
                  <button onClick={() => handleAction(review.id, 'reject')} style={{ backgroundColor: '#ef4444' }}>
                    Reject
                  </button>
                </div>
              )}

              {modifyId === review.id && (
                <div style={{ marginTop: '1rem', padding: '1rem', backgroundColor: '#f3f4f6', borderRadius: '0.375rem' }}>
                  <input
                    type="text"
                    placeholder="Enter team name"
                    value={modifyTeam}
                    onChange={(e) => setModifyTeam(e.target.value)}
                    style={{ width: '100%', marginBottom: '0.5rem' }}
                  />
                  <div className="flex" style={{ gap: '0.5rem' }}>
                    <button onClick={() => handleAction(review.id, 'modify', modifyTeam)}>
                      Confirm
                    </button>
                    <button onClick={() => setModifyId(null)} style={{ backgroundColor: '#6b7280' }}>
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '2rem' }}>
          <p style={{ color: '#6b7280' }}>No reviews in this queue</p>
        </div>
      )}
    </div>
  )
}
