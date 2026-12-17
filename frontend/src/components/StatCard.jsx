import { TrendingUp, TrendingDown } from 'lucide-react'
import clsx from 'clsx'

export default function StatCard({ title, value, sub, icon: Icon, color = 'primary', trend, loading }) {
  const colorMap = {
    primary: 'from-primary-500/20 to-primary-600/10 border-primary-800/40 text-primary-400',
    green:   'from-medical-500/20 to-medical-600/10 border-medical-800/40 text-medical-400',
    amber:   'from-amber-500/20 to-amber-600/10 border-amber-800/40 text-amber-400',
    red:     'from-rose-500/20 to-rose-600/10 border-rose-800/40 text-rose-400',
    cyan:    'from-cyan-500/20 to-cyan-600/10 border-cyan-800/40 text-cyan-400',
    violet:  'from-violet-500/20 to-violet-600/10 border-violet-800/40 text-violet-400',
  }
  const cls = colorMap[color] || colorMap.primary

  if (loading) {
    return (
      <div className="glass-card p-5">
        <div className="skeleton h-4 w-24 mb-3" />
        <div className="skeleton h-8 w-16 mb-2" />
        <div className="skeleton h-3 w-20" />
      </div>
    )
  }

  return (
    <div className={clsx('relative overflow-hidden rounded-2xl border p-5 transition-all duration-200 hover:shadow-card-hover bg-gradient-to-br', cls)}>
      <div className="flex items-start justify-between">
        <div className="flex-1 min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">{title}</p>
          <p className="text-3xl font-extrabold text-slate-100 leading-none mb-1">
            {value ?? <span className="text-slate-500 text-lg font-normal">—</span>}
          </p>
          {sub && <p className="text-xs text-slate-500 mt-1 truncate">{sub}</p>}
          {trend !== undefined && (
            <div className={clsx('flex items-center gap-1 mt-2 text-xs font-medium', trend >= 0 ? 'text-medical-400' : 'text-rose-400')}>
              {trend >= 0 ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
              {Math.abs(trend).toFixed(1)}% vs last round
            </div>
          )}
        </div>
        {Icon && (
          <div className={clsx('p-2.5 rounded-xl bg-slate-900/50 border border-slate-800/50')}>
            <Icon className="w-5 h-5 opacity-80" />
          </div>
        )}
      </div>
      {/* Subtle glow */}
      <div className="absolute -bottom-4 -right-4 w-20 h-20 rounded-full bg-current opacity-5 blur-2xl" />
    </div>
  )
}
