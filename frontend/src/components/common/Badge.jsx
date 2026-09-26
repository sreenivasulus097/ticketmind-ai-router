import { TOPIC_COLORS, URGENCY_COLORS, STATUS_COLORS } from '../../utils/constants'

export function Badge({ variant = 'topic', value, size = 'md' }) {
  const colorMap = {
    topic: TOPIC_COLORS,
    urgency: URGENCY_COLORS,
    status: STATUS_COLORS
  }

  const colors = colorMap[variant]
  const bgColor = colors[value]
  const sizeClass = size === 'sm' ? 'badge-sm' : 'badge'

  return (
    <span
      className={sizeClass}
      style={{
        backgroundColor: `${bgColor}20`,
        color: bgColor,
        borderRadius: '9999px'
      }}
    >
      {value}
    </span>
  )
}
