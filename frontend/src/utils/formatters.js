/**
 * @param {string} dateString
 * @returns {string}
 */
export function formatDate(dateString) {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

/**
 * @param {number} value
 * @returns {string}
 */
export function formatConfidence(value) {
  return `${(value * 100).toFixed(1)}%`
}

/**
 * @param {number} ms
 * @returns {string}
 */
export function formatLatency(ms) {
  if (ms > 1000) return `${(ms / 1000).toFixed(1)}s`
  return `${Math.round(ms)}ms`
}

/**
 * @param {number} usd
 * @returns {string}
 */
export function formatCurrency(usd) {
  return `$${usd.toFixed(4)}`
}

/**
 * @param {string} text
 * @param {number} maxLength
 * @returns {string}
 */
export function truncateText(text, maxLength = 100) {
  if (!text) return ''
  return text.length > maxLength ? `${text.substring(0, maxLength)}...` : text
}

/**
 * @param {number} value
 * @returns {string}
 */
export function getConfidenceColor(value) {
  if (value >= 0.85) return 'high'
  if (value >= 0.60) return 'medium'
  return 'low'
}

/**
 * @param {number} value
 * @returns {string}
 */
export function getConfidenceLabel(value) {
  if (value >= 0.85) return 'High'
  if (value >= 0.60) return 'Medium'
  return 'Low'
}

/**
 * @param {Date} date
 * @returns {string}
 */
export function getRelativeTime(date) {
  if (!date) return ''
  const now = new Date()
  const seconds = Math.floor((now - date) / 1000)

  if (seconds < 60) return 'just now'
  const minutes = Math.floor(seconds / 60)
  if (minutes < 60) return `${minutes}m ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  if (days < 7) return `${days}d ago`
  if (days < 30) return `${Math.floor(days / 7)}w ago`
  const months = Math.floor(days / 30)
  return `${months}mo ago`
}
