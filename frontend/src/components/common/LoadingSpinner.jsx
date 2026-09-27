export function LoadingSpinner({ size = 'md', message = '' }) {
  const sizeStyles = {
    sm: { width: '20px', height: '20px' },
    md: { width: '40px', height: '40px' },
    lg: { width: '60px', height: '60px' }
  }

  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '48px 24px',
      minHeight: '300px',
      color: 'var(--text-secondary)'
    }}>
      <div style={{
        ...sizeStyles[size],
        border: '3px solid var(--border)',
        borderTop: '3px solid var(--accent)',
        borderRadius: '50%',
        animation: 'spin 1s linear infinite',
        marginBottom: message ? '16px' : '0'
      }} />
      {message && (
        <p style={{
          marginTop: '16px',
          fontSize: '14px',
          color: 'var(--text-secondary)'
        }}>
          {message}
        </p>
      )}
    </div>
  )
}
