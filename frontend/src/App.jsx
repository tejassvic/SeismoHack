import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom'
import { useState, useEffect } from 'react'
import Home from './pages/Home'
import ImpactMap from './pages/ImpactMap'
import Simulation from './pages/Simulation'
import Logs from './pages/Logs'
import DosAndDonts from './pages/DosAndDonts'
import NotFound from './pages/NotFound'
import LoadingScreen from './pages/LoadingScreen'
import { NotificationProvider } from './components/NotificationToast'
import { useUsageTracker } from './hooks/useUsageTracker'
import { API_BASE_URL, APP_CONFIG } from './config'
import './App.css'

// All navigation items
const allNavItems = [
  { to: '/', label: 'Dashboard', icon: '📊' },
  { to: '/impact', label: 'Impact Map', icon: '🗺️' },
  { to: '/simulate', label: 'CAP Simulation', icon: '🚨' },
  { to: '/logs', label: 'System Logs', icon: '📋' },
  { to: '/dosanddonts', label: "Do's & Don'ts", icon: '📖' },
]

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem('darkMode');
    return saved ? JSON.parse(saved) : false;
  });
  const [apiStatus, setApiStatus] = useState('checking');
  const [loading, setLoading] = useState(true);
  const { trackPage, getSortedPages } = useUsageTracker();

  // Toggle dark mode
  useEffect(() => {
    document.body.classList.toggle('dark-mode', darkMode);
    localStorage.setItem('darkMode', JSON.stringify(darkMode));
  }, [darkMode]);

  // Check API health and hide loading screen
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/health`);
        const data = await res.json();
        setApiStatus(data.database === 'connected' ? 'healthy' : 'degraded');
      } catch {
        setApiStatus('offline');
      } finally {
        // Hide loading screen after 2s minimum (for animation) or when API responds
        setTimeout(() => setLoading(false), 500);
      }
    };
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const statusConfig = {
    healthy: { color: 'bg-emerald-500', text: 'All Systems Operational' },
    degraded: { color: 'bg-amber-500', text: 'Degraded Performance' },
    offline: { color: 'bg-red-500', text: 'API Offline' },
    checking: { color: 'bg-gray-400', text: 'Checking...' },
  };
  const status = statusConfig[apiStatus];

  return (
    <Router>
      {/* Loading Screen */}
      {loading && <LoadingScreen />}
      
      <NotificationProvider>
      <div className="flex h-screen" style={{ backgroundColor: 'var(--bg-color)' }}>
        {/* Mobile overlay */}
        {sidebarOpen && (
          <div 
            className="fixed inset-0 bg-black/50 z-20 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        {/* Sidebar */}
        <aside className={`
          fixed lg:static inset-y-0 left-0 z-30 w-72
          bg-gradient-brand
          transform transition-transform duration-300 ease-in-out
          ${sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'}
          flex flex-col
        `}>
          {/* Brand */}
          <div className="p-6 border-b border-white/10">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-400 to-purple-600 flex items-center justify-center text-xl shadow-lg">
                🌍
              </div>
              <div>
                <h1 className="text-lg font-bold text-white">{APP_CONFIG.APP_NAME}</h1>
                <p className="text-xs text-blue-300/80">{APP_CONFIG.APP_TAGLINE}</p>
              </div>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
            {/* Track page on route change */}
            {(() => {
              const sorted = getSortedPages();
              // Sort: frequently visited first, then alphabetical for rest
              const items = [...allNavItems].sort((a, b) => {
                const aIdx = sorted.indexOf(a.label);
                const bIdx = sorted.indexOf(b.label);
                if (aIdx !== -1 && bIdx !== -1) return aIdx - bIdx;
                if (aIdx !== -1) return -1;
                if (bIdx !== -1) return 1;
                return allNavItems.indexOf(a) - allNavItems.indexOf(b);
              });
              return items.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                onClick={() => {
                  setSidebarOpen(false);
                  trackPage(item.label);
                }}
                className={({ isActive }) =>
                  `sidebar-link ${isActive ? 'sidebar-link-active' : 'sidebar-link-inactive'}`
                }
              >
                <span className="text-lg">{item.icon}</span>
                <span>{item.label}</span>
                {getSortedPages().indexOf(item.label) === 0 && (
                  <span className="ml-auto text-xs bg-amber-400/20 text-amber-300 px-1.5 py-0.5 rounded-full">top</span>
                )}
              </NavLink>
            ))})()}
          </nav>

          {/* Footer */}
          <div className="p-4 border-t border-white/10 space-y-3">
            {/* Dark Mode Toggle */}
            <button
              onClick={() => setDarkMode(!darkMode)}
              className="w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium text-gray-400 hover:bg-white/5 hover:text-white transition-all duration-200"
            >
              <span className="text-lg">{darkMode ? '☀️' : '🌙'}</span>
              <span>{darkMode ? 'Light Mode' : 'Dark Mode'}</span>
            </button>
            <p className="text-xs text-gray-500 text-center">Team Meow · SeismoHack</p>
          </div>
        </aside>

        {/* Main Content */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Top Bar */}
          <header className="h-16 border-b flex items-center px-6 gap-4 sticky top-0 z-10" style={{ backgroundColor: 'var(--header-bg)', borderColor: 'var(--header-border)' }}>
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="lg:hidden p-2 rounded-lg hover:bg-gray-100 transition-colors dark-mode:hover:bg-gray-800"
              aria-label="Toggle sidebar"
            >
              <svg className="w-6 h-6" style={{ color: 'var(--text-color)' }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            
            <div className="flex-1" />
            
            {/* Status indicator */}
            <div className="flex items-center gap-2 text-sm" style={{ color: 'var(--text-color)' }}>
              <span className={`w-2 h-2 rounded-full ${status.color} animate-pulse`} />
              <span className="hidden sm:inline opacity-70">{status.text}</span>
            </div>
          </header>

          {/* Page Content */}
          <main className="flex-1 overflow-y-auto p-6 lg:p-8">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/impact/:eventId?" element={<ImpactMap darkMode={darkMode} />} />
              <Route path="/simulate" element={<Simulation />} />
              <Route path="/logs" element={<Logs />} />
              <Route path="/dosanddonts" element={<DosAndDonts />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </main>
        </div>
      </div>
      </NotificationProvider>
    </Router>
  )
}

export default App
