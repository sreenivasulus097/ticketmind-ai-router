export function Badge({ variant = 'status', value, size = 'md' }) {
  const getClassName = () => {
    let baseClass = 'badge'
    if (size === 'sm') baseClass += ' badge-sm'

    // Map variant to class prefix
    if (variant === 'status') {
      return `${baseClass} badge-${value?.toLowerCase()}`
    } else if (variant === 'topic') {
      return `${baseClass} badge-${value?.toLowerCase()}`
    } else if (variant === 'urgency') {
      return `${baseClass} badge-${value?.toLowerCase()}`
    }

    return baseClass
  }

  return (
    <span className={getClassName()}>
      {variant !== 'status' ? null : <span className="badge-dot" />}
      {value}
    </span>
  )
}
