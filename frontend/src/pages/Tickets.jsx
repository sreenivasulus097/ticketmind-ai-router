import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTickets } from '../hooks/useTickets'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatDate, getRelativeTime } from '../utils/formatters'

export function Tickets() {
  const navigate = useNavigate()
  const [filters, setFilters] = useState({ page: 1, per_page: 25, status: '', topic: '' })
  const [searchQuery, setSearchQuery] = useState('')
  const { data, isLoading } = useTickets(filters)

  if (isLoading) return <LoadingSpinner message="Loading tickets..." />

  const tickets = data?.tickets || []
  const total = data?.total || 0
  const pages = data?.pages || 1

  const hasActiveFilters = filters.status || filters.topic || searchQuery

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1 className="page-title">Tickets</h1>
          <p className="page-subtitle">Manage and track all support tickets</p>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="card" style={{ marginBottom: '24px', padding: '16px' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '12px', alignItems: 'flex-end' }}>
          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
              🔍 Search
            </label>
            <input
              type="text"
              placeholder="Search by subject or email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
              Status
            </label>
            <select
              value={filters.status}
              onChange={(e) => setFilters({ ...filters, status: e.target.value, page: 1 })}
            >
              <option value="">All Status</option>
              <option value="received">Received</option>
              <option value="preprocessing">Preprocessing</option>
              <option value="classifying">Classifying</option>
              <option value="routing">Routing</option>
              <option value="routed">Routed</option>
              <option value="human_review">Human Review</option>
              <option value="failed">Failed</option>
            </select>
          </div>

          <div>
            <label style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'block', marginBottom: '6px' }}>
              Results Per Page
            </label>
            <select
              value={filters.per_page}
              onChange={(e) => setFilters({ ...filters, per_page: parseInt(e.target.value) })}
            >
              <option value={10}>10 per page</option>
              <option value={25}>25 per page</option>
              <option value={50}>50 per page</option>
            </select>
          </div>

          {hasActiveFilters && (
            <button
              className="btn btn-ghost"
              onClick={() => {
                setFilters({ page: 1, per_page: 25, status: '', topic: '' })
                setSearchQuery('')
              }}
            >
              Clear Filters
            </button>
          )}
        </div>
      </div>

      {/* Tickets Table */}
      {tickets.length > 0 ? (
        <div>
          <div className="card" style={{ padding: 0, overflow: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: '8%' }}>#</th>
                  <th style={{ width: '35%' }}>Subject</th>
                  <th style={{ width: '15%' }}>Topic</th>
                  <th style={{ width: '10%' }}>Urgency</th>
                  <th style={{ width: '15%' }}>Confidence</th>
                  <th style={{ width: '12%' }}>Status</th>
                  <th style={{ width: '12%' }}>Created</th>
                </tr>
              </thead>
              <tbody>
                {tickets.map((t, idx) => (
                  <tr key={t.id} onClick={() => navigate(`/tickets/${t.id}`)}>
                    <td><code style={{ fontSize: '11px', color: 'var(--text-muted)' }}>{idx + 1}</code></td>
                    <td style={{ fontWeight: '500' }}>{t.subject}</td>
                    <td><Badge variant="topic" value={t.topic} size="sm" /></td>
                    <td><Badge variant="urgency" value={t.urgency} size="sm" /></td>
                    <td>
                      <ConfidenceMeter
                        value={t.ml_confidence || 0.5}
                        showLabel={true}
                        size="sm"
                      />
                    </td>
                    <td><Badge variant="status" value={t.status} size="sm" /></td>
                    <td style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                      {getRelativeTime(new Date(t.created_at))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="pagination" style={{ marginTop: '16px' }}>
            <span className="pagination-info">
              Showing {(filters.page - 1) * filters.per_page + 1}-{Math.min(filters.page * filters.per_page, total)} of {total} tickets
            </span>
            <div style={{ display: 'flex', gap: '8px' }}>
              <button
                className="btn btn-ghost"
                disabled={filters.page === 1}
                onClick={() => setFilters({ ...filters, page: Math.max(1, filters.page - 1) })}
              >
                ← Prev
              </button>
              <span style={{ padding: '8px 12px', fontSize: '13px', color: 'var(--text-secondary)' }}>
                Page {filters.page} of {pages}
              </span>
              <button
                className="btn btn-ghost"
                disabled={filters.page >= pages}
                onClick={() => setFilters({ ...filters, page: Math.min(pages, filters.page + 1) })}
              >
                Next →
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="empty-state">
          <div className="empty-state-icon">🎫</div>
          <div className="empty-state-title">No tickets found</div>
          <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
            Try adjusting your filters or search terms
          </p>
        </div>
      )}
    </div>
  )
}
