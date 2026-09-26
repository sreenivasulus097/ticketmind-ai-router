import { getConfidenceColor } from '../../utils/formatters'

export function ConfidenceMeter({ value, showLabel = true, size = 'md' }) {
  const color = getConfidenceColor(value)
  const colorMap = {
    high: '#10b981',
    medium: '#f59e0b',
    low: '#ef4444'
  }

  const height = size === 'sm' ? '4px' : '8px'
  const percentage = value * 100

  return (
    <div style={{ marginBottom: showLabel ? '0.5rem' : 0 }}>
      <div style={{
        width: '100%',
        height,
        backgroundColor: '#e5e7eb',
        borderRadius: '9999px',
        overflow: 'hidden'
      }}>
        <div style={{
          width: `${percentage}%`,
          height: '100%',
          backgroundColor: colorMap[color],
          transition: 'width 0.3s'
        }} />
      </div>
      {showLabel && (
        <div style={{ fontSize: '12px', marginTop: '4px' }}>
          {(percentage).toFixed(1)}%
        </div>
      )}
    </div>
  )
}
