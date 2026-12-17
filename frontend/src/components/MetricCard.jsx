export default function MetricCard({ label, value, unit, good, neutral }) {
  const color = value == null
    ? 'text-slate-500'
    : good
    ? 'text-medical-400'
    : neutral
    ? 'text-amber-400'
    : 'text-slate-200'

  return (
    <div className="bg-slate-900/60 border border-slate-800/60 rounded-xl p-4 text-center">
      <p className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">{label}</p>
      <p className={`text-2xl font-extrabold ${color}`}>
        {value != null ? `${typeof value === 'number' && value < 1 ? (value * 100).toFixed(1) : value}${unit || ''}` : '—'}
      </p>
    </div>
  )
}
