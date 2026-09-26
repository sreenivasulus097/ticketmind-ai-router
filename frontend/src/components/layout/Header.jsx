export function Header() {
  return (
    <header style={{
      borderBottom: '1px solid #e5e7eb',
      padding: '1rem 1.5rem',
      backgroundColor: '#ffffff',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center'
    }}>
      <h1 style={{ fontSize: '1.125rem', fontWeight: 600 }}>Support Ticket Management</h1>
      <div style={{ fontSize: '12px', color: '#6b7280' }}>
        {new Date().toLocaleDateString()}
      </div>
    </header>
  )
}
