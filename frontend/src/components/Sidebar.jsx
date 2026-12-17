import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Hospital, Brain, Radio, ShieldCheck,
  BarChart3, FlaskConical, ScrollText, Settings, Database,
  Activity, ChevronRight,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/hospitals', icon: Hospital, label: 'Hospitals' },
  { to: '/datasets', icon: Database, label: 'Datasets' },
  { to: '/predictions', icon: Brain, label: 'Predictions' },
  { to: '/training', icon: Radio, label: 'FL Training' },
  { to: '/security', icon: ShieldCheck, label: 'Security' },
  { to: '/analytics', icon: BarChart3, label: 'Analytics' },
  { to: '/experiments', icon: FlaskConical, label: 'Experiments' },
  { to: '/audit', icon: ScrollText, label: 'Audit Logs', role: 'researcher' },
  { to: '/admin', icon: Settings, label: 'Admin', role: 'admin' },
]

export default function Sidebar() {
  const { user, isAdmin, isResearcher } = useAuth()

  const canAccess = (item) => {
    if (!item.role) return true
    if (item.role === 'admin') return isAdmin
    if (item.role === 'researcher') return isResearcher
    return true
  }

  return (
    <aside className="fixed left-0 top-[72px] bottom-0 w-56 bg-slate-950 border-r border-slate-800/60 flex flex-col py-4 z-40 hidden lg:flex">
      <div className="px-3 mb-4">
        <div className="flex items-center gap-2 px-3 py-2 bg-primary-950/40 rounded-xl border border-primary-900/30">
          <Activity className="w-4 h-4 text-primary-400" />
          <div>
            <p className="text-[11px] font-semibold text-primary-300">Federated Network</p>
            <p className="text-[10px] text-slate-500">3 Simulated Hospitals</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-2 space-y-0.5">
        {navItems.filter(canAccess).map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `group flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-primary-950/70 text-primary-300 border border-primary-900/40'
                  : 'text-slate-500 hover:text-slate-200 hover:bg-slate-800/60'
              }`
            }
          >
            {({ isActive }) => (
              <>
                <Icon className={`w-4 h-4 flex-shrink-0 ${isActive ? 'text-primary-400' : 'group-hover:text-slate-300'}`} />
                <span className="flex-1">{label}</span>
                {isActive && <ChevronRight className="w-3.5 h-3.5 text-primary-500" />}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User info bottom */}
      {user && (
        <div className="px-3 pt-4 border-t border-slate-800/60">
          <div className="px-3 py-2 rounded-xl bg-slate-900/60">
            <p className="text-xs font-semibold text-slate-300 truncate">{user.full_name}</p>
            <p className="text-[10px] text-slate-500 capitalize mt-0.5">{user.role?.replace('_', ' ')}</p>
          </div>
        </div>
      )}
    </aside>
  )
}
