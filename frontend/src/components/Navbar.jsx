import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Activity, LogOut, User, Shield } from 'lucide-react'

export default function Navbar() {
  const { user, logout, isAuthenticated } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  const navLinks = [
    { to: '/', label: 'Home' },
    { to: '/dashboard', label: 'Dashboard' },
    { to: '/hospitals', label: 'Hospitals' },
    { to: '/predictions', label: 'Predictions' },
    { to: '/training', label: 'FL Training' },
    { to: '/security', label: 'Security' },
    { to: '/analytics', label: 'Analytics' },
    { to: '/experiments', label: 'Experiments' },
    { to: '/about', label: 'About' },
  ]

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-950/90 backdrop-blur-xl border-b border-slate-800/60">
      <div className="max-w-screen-2xl mx-auto px-4 lg:px-6">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="relative">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-500 to-indigo-600 flex items-center justify-center shadow-lg group-hover:shadow-primary-500/40 transition-shadow">
                <Activity className="w-5 h-5 text-white" />
              </div>
              <div className="absolute -top-0.5 -right-0.5 w-3 h-3 rounded-full bg-medical-500 border-2 border-slate-950" />
            </div>
            <div className="flex flex-col leading-none">
              <span className="text-lg font-extrabold tracking-tight text-gradient">MedFed</span>
              <span className="text-[10px] text-slate-500 font-medium tracking-wider uppercase">Healthcare AI</span>
            </div>
          </Link>

          {/* Nav Links */}
          <div className="hidden xl:flex items-center gap-1">
            {navLinks.map(({ to, label }) => {
              const active = location.pathname === to || (to !== '/' && location.pathname.startsWith(to))
              return (
                <Link
                  key={to}
                  to={to}
                  className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                    active
                      ? 'text-primary-400 bg-primary-950/60'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                >
                  {label}
                </Link>
              )
            })}
          </div>

          {/* Right side */}
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <>
                <div className="hidden sm:flex items-center gap-2 bg-slate-800/60 rounded-xl px-3 py-1.5 border border-slate-700/50">
                  <div className="w-6 h-6 rounded-full bg-primary-600 flex items-center justify-center">
                    <User className="w-3.5 h-3.5 text-white" />
                  </div>
                  <div className="flex flex-col leading-none">
                    <span className="text-xs font-semibold text-slate-200">{user?.full_name?.split(' ')[0]}</span>
                    <span className="text-[10px] text-slate-500 capitalize">{user?.role?.replace('_', ' ')}</span>
                  </div>
                </div>
                {user?.role === 'admin' && (
                  <Link to="/admin" className="p-2 rounded-lg text-slate-400 hover:text-primary-400 hover:bg-slate-800 transition-all" title="Admin">
                    <Shield className="w-4 h-4" />
                  </Link>
                )}
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition-all"
                >
                  <LogOut className="w-4 h-4" />
                  <span className="hidden sm:inline">Logout</span>
                </button>
              </>
            ) : (
              <Link to="/login" className="btn-primary text-sm py-2 px-4">
                Sign In
              </Link>
            )}
          </div>
        </div>
      </div>

      {/* Disclaimer bar */}
      <div className="bg-amber-950/40 border-t border-amber-900/40 text-center py-1">
        <span className="text-[10px] text-amber-500/80 font-medium tracking-wide">
          ⚠ Simulated Federated Healthcare Environment — For Educational and Research Purposes Only
        </span>
      </div>
    </nav>
  )
}
