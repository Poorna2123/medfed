import { CheckCircle, Loader2, Circle, AlertTriangle } from 'lucide-react'

export default function TrainingProgress({ rounds, totalRounds, clients, status }) {
  const pct = totalRounds > 0 ? Math.round((rounds / totalRounds) * 100) : 0

  const steps = [
    'Local Training',
    'DP Protection',
    'Update Validation',
    'Secure Aggregation',
    'FedAvg / FedProx',
    'Global Model',
  ]

  const activeStep = status === 'training' ? Math.floor((rounds / (totalRounds || 1)) * steps.length) : 0

  return (
    <div className="space-y-5">
      {/* Progress bar */}
      <div>
        <div className="flex justify-between text-xs text-slate-400 mb-2">
          <span>Round {rounds} / {totalRounds}</span>
          <span className="font-semibold">{pct}%</span>
        </div>
        <div className="h-2.5 bg-slate-800 rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-primary-500 to-indigo-500 rounded-full transition-all duration-700"
            style={{ width: `${pct}%` }}
          />
        </div>
      </div>

      {/* Client status */}
      {clients?.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Hospital Clients</p>
          {clients.map((c) => (
            <div key={c.client_id} className="flex items-center justify-between bg-slate-900/50 rounded-xl px-3 py-2.5 border border-slate-800/50">
              <div className="flex items-center gap-2.5">
                {c.status === 'training' ? (
                  <Loader2 className="w-4 h-4 text-primary-400 animate-spin" />
                ) : c.status === 'completed' || c.anomaly_status !== 'suspicious' ? (
                  <CheckCircle className="w-4 h-4 text-medical-400" />
                ) : (
                  <AlertTriangle className="w-4 h-4 text-amber-400" />
                )}
                <span className="text-sm font-medium text-slate-300">{c.hospital_name}</span>
              </div>
              <div className="flex items-center gap-3 text-xs text-slate-500">
                {c.local_accuracy != null && (
                  <span>{(c.local_accuracy * 100).toFixed(1)}%</span>
                )}
                {c.anomaly_status === 'suspicious' && (
                  <span className="badge-danger text-[10px]">Suspicious</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pipeline steps */}
      <div>
        <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-3">FL Pipeline</p>
        <div className="relative">
          {steps.map((step, i) => {
            const done = i < activeStep
            const active = i === activeStep && status === 'training'
            return (
              <div key={step} className="flex items-center gap-3 mb-2 last:mb-0">
                <div className="flex flex-col items-center">
                  {done ? (
                    <CheckCircle className="w-5 h-5 text-medical-400" />
                  ) : active ? (
                    <Loader2 className="w-5 h-5 text-primary-400 animate-spin" />
                  ) : (
                    <Circle className="w-5 h-5 text-slate-700" />
                  )}
                  {i < steps.length - 1 && (
                    <div className={`w-0.5 h-4 mt-0.5 ${done ? 'bg-medical-700' : 'bg-slate-800'}`} />
                  )}
                </div>
                <span className={`text-sm ${done ? 'text-medical-400' : active ? 'text-primary-300 font-medium' : 'text-slate-600'}`}>
                  {step}
                </span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
