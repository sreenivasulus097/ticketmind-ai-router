import { useState, useEffect } from 'react'
import { useLocation, Link } from 'react-router-dom'
import api from '../../services/api'
import './Sidebar.css'

export function Sidebar() {
  const [isExpanded, setIsExpanded] = useState(true)
  const [pendingReviewCount, setPendingReviewCount] = useState(0)
  const location = useLocation()

  useEffect(() => {
    const fetchPendingReviews = async () => {
      try {
        const response = await api.get('/api/v1/dashboard/overview')
        const count = response.data.human_review_pending || 0
        setPendingReviewCount(count)
      } catch (error) {
        console.error('Failed to fetch pending reviews count:', error)
      }
    }
    fetchPendingReviews()
    // Refresh every 30 seconds to keep count updated
    const interval = setInterval(fetchPendingReviews, 30000)
    return () => clearInterval(interval)
  }, [])

  const navItems = [
    { icon: '🏠', label: 'Dashboard', path: '/' },
    { icon: '🎫', label: 'Tickets', path: '/tickets' },
    { icon: '👁️', label: 'Reviews', path: '/reviews', badge: pendingReviewCount },
    { icon: '⚙️', label: 'Rules', path: '/rules' },
    { icon: '📊', label: 'Performance', path: '/performance' },
  ]

  const isActive = (path) => location.pathname === path

  return (
    <aside className={`sidebar ${isExpanded ? 'expanded' : 'collapsed'}`}>
      {/* Logo */}
      <div className="sidebar-logo">
        <div className="logo-circle">TM</div>
        {isExpanded && <span className="logo-text">TicketMind</span>}
      </div>

      {/* Navigation */}
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <Link
            key={item.path}
            to={item.path}
            className={`nav-item ${isActive(item.path) ? 'active' : ''}`}
            title={!isExpanded ? item.label : ''}
          >
            <span className="nav-icon">{item.icon}</span>
            {isExpanded && <span className="nav-label">{item.label}</span>}
            {isExpanded && item.badge && (
              <span className="nav-badge">{item.badge}</span>
            )}
          </Link>
        ))}
      </nav>

      {/* User Avatar & Toggle */}
      <div className="sidebar-footer">
        <div className="user-avatar">👤</div>
        <button
          className="toggle-btn"
          onClick={() => setIsExpanded(!isExpanded)}
          title={isExpanded ? 'Collapse' : 'Expand'}
        >
          {isExpanded ? '◀' : '▶'}
        </button>
      </div>
    </aside>
  )
}
