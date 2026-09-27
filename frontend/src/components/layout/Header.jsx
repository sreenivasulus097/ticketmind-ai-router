import { useLocation } from 'react-router-dom'
import { useState, useEffect } from 'react'
import './Header.css'

export function Header() {
  const location = useLocation()
  const [lastUpdate, setLastUpdate] = useState(new Date())
  const [isAutoRefresh, setIsAutoRefresh] = useState(true)

  const pageNames = {
    '/': 'Dashboard',
    '/tickets': 'Tickets',
    '/reviews': 'Human Review',
    '/rules': 'Routing Rules',
    '/performance': 'Performance Analytics'
  }

  const currentPageName = pageNames[location.pathname] || 'Dashboard'

  const formatTime = (date) => {
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    })
  }

  const handleRefresh = () => {
    setLastUpdate(new Date())
    window.location.reload()
  }

  return (
    <header className="header">
      <div className="header-left">
        <h1 className="header-title">{currentPageName}</h1>
      </div>

      <div className="header-right">
        <div className="header-info">
          {isAutoRefresh && <span className="auto-refresh-indicator" title="Auto-refresh enabled" />}
          <span className="environment-badge">PRODUCTION</span>
          <span className="last-update">Updated {formatTime(lastUpdate)}</span>
        </div>

        <button
          className="refresh-btn"
          onClick={handleRefresh}
          title="Refresh data"
        >
          ⟳
        </button>
      </div>
    </header>
  )
}
