import { useLocation, Link } from 'react-router-dom'

export function Sidebar() {
  const location = useLocation()
  const navItems = [
    { label: 'Dashboard', path: '/dashboard' },
    { label: 'Tickets', path: '/tickets' },
    { label: 'Human Review', path: '/reviews' },
    { label: 'Routing Rules', path: '/rules' },
    { label: 'Performance', path: '/performance' }
  ]

  return (
    <aside style={{
      width: '250px',
      backgroundColor: '#1f2937',
      color: '#f3f4f6',
      padding: '1.5rem 0',
      overflow: 'auto',
      borderRight: '1px solid #374151'
    }}>
      <h1 style={{ padding: '0 1.5rem', marginBottom: '2rem', fontSize: '1.25rem' }}>Ticket Router</h1>
      <nav>
        {navItems.map(item => (
          <Link
            key={item.path}
            to={item.path}
            style={{
              display: 'block',
              padding: '0.75rem 1.5rem',
              color: location.pathname === item.path ? '#3b82f6' : '#d1d5db',
              textDecoration: 'none',
              borderLeft: location.pathname === item.path ? '3px solid #3b82f6' : '3px solid transparent',
              paddingLeft: location.pathname === item.path ? '1.47rem' : '1.5rem'
            }}
          >
            {item.label}
          </Link>
        ))}
      </nav>
    </aside>
  )
}
