export function EmptyState({ title, description, action = null }) {
  return (
    <div style={{ textAlign: 'center', padding: '3rem 1rem' }}>
      <h2 style={{ fontSize: '1.5rem', marginBottom: '0.5rem' }}>{title}</h2>
      <p style={{ color: '#6b7280', marginBottom: '1.5rem' }}>{description}</p>
      {action && <button onClick={action.onClick}>{action.label}</button>}
    </div>
  )
}
