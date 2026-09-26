export const TICKET_STATUS = {
  RECEIVED: 'received',
  PREPROCESSING: 'preprocessing',
  CLASSIFYING: 'classifying',
  ROUTING: 'routing',
  ROUTED: 'routed',
  HUMAN_REVIEW: 'human_review',
  FAILED: 'failed'
}

export const TICKET_TOPICS = ['Billing', 'Technical', 'Account', 'Fraud', 'Refund', 'General']
export const TICKET_URGENCIES = ['Critical', 'High', 'Medium', 'Low']
export const ROUTING_PATHS = ['high_confidence', 'agent_workflow', 'human_review']
export const REVIEW_STATUSES = ['pending', 'approved', 'modified', 'rejected']

export const CONFIDENCE_THRESHOLDS = {
  HIGH: 0.85,
  MEDIUM: 0.60
}

export const STATUS_COLORS = {
  received: '#6b7280',
  preprocessing: '#3b82f6',
  classifying: '#8b5cf6',
  routing: '#f59e0b',
  routed: '#10b981',
  human_review: '#f97316',
  failed: '#ef4444'
}

export const URGENCY_COLORS = {
  Critical: '#ef4444',
  High: '#f97316',
  Medium: '#f59e0b',
  Low: '#10b981'
}

export const TOPIC_COLORS = {
  Billing: '#3b82f6',
  Technical: '#8b5cf6',
  Account: '#06b6d4',
  Fraud: '#ef4444',
  Refund: '#f59e0b',
  General: '#6b7280'
}
