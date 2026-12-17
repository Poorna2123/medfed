import StatusBadge from './StatusBadge'
import { Hospital, Users, Activity, Shield, Clock, Zap, TrendingUp, Database } from 'lucide-react'

export default function HospitalCard({ hospital }) {
  const {
    hospital_name, hospital_id, status, dataset_type, num_samples,
    current_round, local_accuracy, local_loss, privacy_enabled,
    last_training_time, anomaly_status, anomaly_score, communication_bytes,
    all_rounds = [],
  } = hospital

  const formatBytes = (b) => {
    if (!b || b === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(b) / Math.log(k))
    return `${(b / Math.pow(k, i)).toFixed(1)} ${sizes[Math.min(i, 3)]}`
  }

  const formatTime = (iso) => {
    if (!iso) return null
    try {
      return new Date(iso).toLocaleString()
    } catch { return null }
  }

  const hasData = num_samples > 0 || local_accuracy != null || current_round > 0

  return (
    <div className="glass-card p-5 hover:border-slate-700/80 transition-all duration-200 hover:shadow-card-hover animate-slide-up flex flex-col gap-4">

      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-600 to-indigo-700 flex items-center justify-center shadow-lg flex-shrink-0">
            <Hospital className="w-5 h-5 text-white" />
          </div>
          <div className="min-w-0">
            <h3 className="font-bold text-slate-100 truncate">{hospital_name}</h3>
            <p className="text-xs text-slate-500 font-mono">{hospital_id}</p>
          </div>
        </div>
        <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
          <StatusBadge status={anomaly_status === 'suspicious' ? 'suspicious' : (status || 'online')} />
        </div>
      </div>

      {/* Metrics grid */}
      {hasData ? (
        <div className="grid grid-cols-2 gap-2.5">
          <Metric
            icon={Users}
            label="Samples"
            value={num_samples > 0 ? num_samples.toLocaleString() : '—'}
            color={num_samples > 0 ? 'text-slate-200' : 'text-slate-500'}
          />
          <Metric
            icon={Activity}
            label="Round"
            value={current_round > 0 ? current_round : '—'}
            color={current_round > 0 ? 'text-slate-200' : 'text-slate-500'}
          />
          <Metric
            icon={Zap}
            label="Local Accuracy"
            value={local_accuracy != null ? `${(local_accuracy * 100).toFixed(1)}%` : '—'}
            color={local_accuracy != null ? (local_accuracy > 0.8 ? 'text-green-400' : local_accuracy > 0.6 ? 'text-amber-400' : 'text-slate-300') : 'text-slate-500'}
          />
          <Metric
            icon={TrendingUp}
            label="Local Loss"
            value={local_loss != null ? local_loss.toFixed(4) : '—'}
            color={local_loss != null ? 'text-slate-300' : 'text-slate-500'}
          />
        </div>
      ) : (
        <div className="bg-slate-900/40 rounded-xl p-3 border border-slate-800/50 text-center">
          <p className="text-xs text-slate-500">No training data yet.</p>
          <p className="text-[11px] text-slate-600 mt-0.5">Run FL Training to populate this client.</p>
        </div>
      )}

      {/* Per-round mini history */}
      {all_rounds.length > 0 && (
        <div>
          <p className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1.5">
            Round History ({all_rounds.length} rounds)
          </p>
          <div className="flex gap-1 items-end h-8">
            {all_rounds.slice(-10).map((r, i) => {
              const acc = r.accuracy ?? 0
              const height = Math.max(4, Math.round(acc * 32))
              const color = acc > 0.8 ? 'bg-green-500' : acc > 0.6 ? 'bg-primary-500' : 'bg-amber-500'
              return (
                <div key={i} className="flex-1 flex flex-col items-center justify-end gap-0.5" title={`Round ${r.round}: ${acc ? (acc*100).toFixed(1)+'%' : 'N/A'}`}>
                  <div className={`w-full rounded-sm ${color} opacity-80`} style={{ height: `${height}px` }} />
                </div>
              )
            })}
          </div>
          <div className="flex justify-between text-[9px] text-slate-600 mt-0.5">
            <span>R1</span>
            <span>Accuracy</span>
            <span>R{all_rounds.slice(-10).at(-1)?.round ?? all_rounds.length}</span>
          </div>
        </div>
      )}

      {/* Tags */}
      <div className="flex flex-wrap gap-1.5">
        <span className="badge-neutral text-[10px]">
          {dataset_type === 'image' ? '🫁 X-Ray' : '📊 Tabular'}
        </span>
        <span className={`text-[10px] ${privacy_enabled ? 'badge-success' : 'badge-neutral'}`}>
          <Shield className="w-2.5 h-2.5" />
          {privacy_enabled ? 'DP On' : 'DP Off'}
        </span>
        {anomaly_score > 0 && (
          <span className={`text-[10px] ${anomaly_score > 2.5 ? 'badge-danger' : 'badge-neutral'}`}>
            ⚡ {anomaly_score.toFixed(2)}
          </span>
        )}
        {communication_bytes > 0 && (
          <span className="badge-neutral text-[10px]">
            <Database className="w-2.5 h-2.5" />
            {formatBytes(communication_bytes)}
          </span>
        )}
      </div>

      {/* Footer */}
      {last_training_time && formatTime(last_training_time) && (
        <div className="flex items-center gap-1 pt-2 border-t border-slate-800/60 text-[10px] text-slate-600">
          <Clock className="w-3 h-3" />
          Last trained: {formatTime(last_training_time)}
        </div>
      )}

      <p className="text-[9px] text-slate-600 text-center -mt-1">
        Simulated Client — Academic Demonstration
      </p>
    </div>
  )
}

function Metric({ icon: Icon, label, value, color = 'text-slate-300' }) {
  return (
    <div className="bg-slate-900/50 rounded-xl p-2.5 border border-slate-800/50">
      <div className="flex items-center gap-1.5 mb-1">
        <Icon className="w-3 h-3 text-slate-500 flex-shrink-0" />
        <span className="text-[10px] text-slate-500 uppercase tracking-wide font-semibold truncate">
          {label}
        </span>
      </div>
      <span className={`text-sm font-bold ${color}`}>{value}</span>
    </div>
  )
}
