import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTickets } from '../hooks/useTickets'
import { LoadingSpinner } from '../components/common/LoadingSpinner'
import { Badge } from '../components/common/Badge'
import { ConfidenceMeter } from '../components/common/ConfidenceMeter'
import { formatDate } from '../utils/formatters'
import { TICKET_STATUS, TICKET_TOPICS, TICKET_URGENCIES } from '../utils/constants'

export function Tickets() {
  const navigate = useNavigate()
  const [filters, setFilters] = useState({ page: 1, per_page: 10, status: '' })
  const { data, isLoading } = useTickets(filters)

  if (isLoading) return <LoadingSpinner message="Loading tickets..." />

  const tickets = data?.tickets || []
  const total = data?.total || 0
  const pages = data?.pages || 1

  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Tickets</h2>

      {/* Filters */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <div className="grid grid-4" style={{ gap: '1rem' }}>
          <select
            value={filters.status}
            onChange={(e) => setFilters({ ...filters, status: e.target.value, page: 1 })}
          >
            <option value="">All Status</option>
            {Object.values(TICKET_STATUS).map(s => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            value={filters.per_page}
            onChange={(e) => setFilters({ ...filters, per_page: parseInt(e.target.value) })}
          >
            <option value={10}>10 per page</option>
            <option value={25}>25 per page</option>
            <option value={50}>50 per page</option>
          </select>
          <button onClick={() => setFilters({ page: 1, per_page: 10, status: '' })}>Clear Filters</button>
        </div>
      </div>

      {/* Table */}
      {tickets.length > 0 ? (
        <div className="card">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Subject</th>
                <th>Status</th>
                <th>Requester</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {tickets.map(t => (
                <tr key={t.id} onClick={() => navigate(`/tickets/${t.id}`)} style={{ cursor: 'pointer' }}>
                  <td style={{ fontSize: '11px', fontFamily: 'monospace' }}>{t.id.substring(0, 8)}</td>
                  <td>{t.subject}</td>
                  <td><Badge variant="status" value={t.status} size="sm" /></td>
                  <td style={{ fontSize: '12px' }}>{t.requester_email}</td>
                  <td style={{ fontSize: '12px' }}>{formatDate(t.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {/* Pagination */}
          <div className="flex-between" style={{ marginTop: '1rem' }}>
            <span style={{ fontSize: '12px', color: '#6b7280' }}>
              Showing {tickets.length} of {total} tickets
            </span>
            <div className="flex" style={{ gap: '0.5rem' }}>
              <button
                disabled={filters.page === 1}
                onClick={() => setFilters({ ...filters, page: Math.max(1, filters.page - 1) })}
              >
                Previous
              </button>
              <span style={{ padding: '0.5rem 1rem', textAlign: 'center' }}>
                Page {filters.page} of {pages}
              </span>
              <button
                disabled={filters.page >= pages}
                onClick={() => setFilters({ ...filters, page: Math.min(pages, filters.page + 1) })}
              >
                Next
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '2rem' }}>
          <p style={{ color: '#6b7280' }}>No tickets found</p>
        </div>
      )}
    </div>
  )
}
