import { BarChart2 } from 'lucide-react'

export default function ChartCard({ title, subtitle, children, action }) {
  return (
    <div className="glass-card p-5">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="font-semibold text-slate-200">{title}</h3>
          {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
        </div>
        {action && <div>{action}</div>}
      </div>
      {children || (
        <div className="flex flex-col items-center justify-center h-40 text-slate-600">
          <BarChart2 className="w-8 h-8 mb-2 opacity-30" />
          <p className="text-sm">No data yet</p>
        </div>
      )}
    </div>
  )
}
