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
