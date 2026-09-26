export function LoadingSpinner({ size = 'md', message = '' }) {
  const sizeStyles = {
    sm: { width: '20px', height: '20px' },
    md: { width: '40px', height: '40px' },
    lg: { width: '60px', height: '60px' }
  }

  return (
    <div style={{ textAlign: 'center', padding: '2rem' }}>
      <div style={{
        ...sizeStyles[size],
        border: '3px solid #e5e7eb',
        borderTop: '3px solid #3b82f6',
        borderRadius: '50%',
        animation: 'spin 1s linear infinite',
        margin: '0 auto'
      }} />
      {message && <p style={{ marginTop: '1rem' }}>{message}</p>}
    </div>
  )
}
