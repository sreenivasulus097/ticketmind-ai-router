import { useQuery } from '@tanstack/react-query'
import api from '../services/api'
import { LoadingSpinner } from '../components/common/LoadingSpinner'

export function RoutingRules() {
  const { data, isLoading } = useQuery({
    queryKey: ['routing-rules'],
    queryFn: async () => {
      const { data } = await api.get('/api/v1/dashboard/routing')
      return data
    }
  })

  if (isLoading) return <LoadingSpinner message="Loading rules..." />

  return (
    <div>
      <h2 style={{ marginBottom: '1.5rem' }}>Routing Rules</h2>

      <div className="card">
        <p style={{ color: '#6b7280', fontSize: '13px', marginBottom: '1rem' }}>
          Routing rules are evaluated in priority order (top to bottom). The first matching rule determines the assigned team.
        </p>

        <table>
          <thead>
            <tr>
              <th style={{ width: '50px' }}>Priority</th>
              <th style={{ width: '150px' }}>Rule Name</th>
              <th style={{ width: '100px' }}>Topic</th>
              <th style={{ width: '100px' }}>Urgency</th>
              <th>Assigned Team</th>
              <th style={{ width: '100px' }}>Priority</th>
              <th style={{ width: '50px' }}>Active</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colspan="7" style={{ textAlign: 'center', padding: '2rem', color: '#6b7280' }}>
                Rules data loading from dashboard...
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}
