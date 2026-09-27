import { useEffect, useState } from 'react'

export function ConfidenceMeter({ value, showLabel = true, size = 'md' }) {
  const [displayValue, setDisplayValue] = useState(0)

  useEffect(() => {
    setDisplayValue(value * 100)
  }, [value])

  // Determine confidence level
  let confidenceClass = 'low'
  if (value >= 0.85) confidenceClass = 'high'
  else if (value >= 0.60) confidenceClass = 'medium'

  return (
    <div className="confidence-bar-wrap">
      <div className="confidence-bar-track">
        <div
          className={`confidence-bar-fill ${confidenceClass}`}
          style={{ width: `${displayValue}%` }}
        />
      </div>
      {showLabel && (
        <span className={`confidence-text ${confidenceClass}`}>
          {displayValue.toFixed(0)}%
        </span>
      )}
    </div>
  )
}
