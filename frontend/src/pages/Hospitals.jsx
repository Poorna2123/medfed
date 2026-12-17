import { useEffect, useState } from 'react'
import { hospitalsAPI, trainingAPI } from '../services/api'
import HospitalCard from '../components/HospitalCard'
import { Link } from 'react-router-dom'
import { RefreshCw, Hospital, AlertCircle, Play, CheckCircle, Activity } from 'lucide-react'

export default function Hospitals() {
  const [hospitals, setHospitals] = useState([])
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [hospRes, sessRes] = await Promise.allSettled([
        hospitalsAPI.list(),
        trainingAPI.sessions(),
      ])
      if (hospRes.status === 'fulfilled') {
        setHospitals(hospRes.value.data.hospitals || [])
      } else {
        setError('Failed to load hospital data.')
      }
      if (sessRes.status === 'fulfilled') {
        setSessions(sessRes.value.data.sessions || [])
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  // Stats from latest completed session
  const completedSessions = sessions.filter(s => s.status === 'completed')
  const latestSession = completedSessions[completedSessions.length - 1]
  const hasTrainingData = hospitals.some(h => h.num_samples > 0)

  return (
    <div className="animate-fade-in space-y-5">

      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="section-title">Hospital Network</h1>
          <p className="section-sub">Simulated federated hospital clients</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Simulation notice */}
      <div className="bg-amber-950/30 border border-amber-900/40 rounded-2xl px-4 py-3 flex items-start gap-3">
        <AlertCircle className="w-4 h-4 text-amber-400 flex-shrink-0 mt-0.5" />
        <p className="text-xs text-amber-300">
          All hospitals shown are <strong>simulated clients</strong> for academic demonstration.
          They do not represent real healthcare institutions.
          Each holds a private partition of the training dataset and trains a local model without sharing raw data.
        </p>
      </div>

      {/* Latest session banner */}
      {latestSession ? (
        <div className="glass-card px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <CheckCircle className="w-4 h-4 text-green-400 flex-shrink-0" />
            <div>
              <p className="text-sm font-semibold text-slate-200">
                Latest Training: {latestSession.dataset_type === 'image' ? '🫁 Chest X-Ray' : '📊 Diabetes'} — {latestSession.strategy?.toUpperCase()}
              </p>
              <p className="text-xs text-slate-500">
                {latestSession.total_rounds} rounds · {latestSession.dp_enabled ? 'DP enabled' : 'No DP'} ·{' '}
                {latestSession.secure_aggregation ? 'Secure Aggregation' : 'No SecAgg'}
              </p>
            </div>
          </div>
          {(() => {
            const rounds = (latestSession.round_metrics || []).filter(r => r.global_accuracy != null && r.type !== 'final_test')
            const last = rounds[rounds.length - 1]
            return last ? (
              <div className="flex gap-4">
                <div className="text-center">
                  <p className="text-xs text-slate-500 mb-0.5">Global Acc</p>
                  <p className="text-lg font-bold text-green-400">{(last.global_accuracy * 100).toFixed(1)}%</p>
                </div>
                <div className="text-center">
                  <p className="text-xs text-slate-500 mb-0.5">Loss</p>
                  <p className="text-lg font-bold text-slate-300">{last.global_loss?.toFixed(4) ?? '—'}</p>
                </div>
                <div className="text-center">
                  <p className="text-xs text-slate-500 mb-0.5">Rounds</p>
                  <p className="text-lg font-bold text-primary-400">{rounds.length}</p>
                </div>
              </div>
            ) : null
          })()}
        </div>
      ) : !loading && (
        <div className="glass-card px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <Activity className="w-4 h-4 text-slate-500" />
            <p className="text-sm text-slate-400">No training sessions yet. Hospital metrics will populate after training.</p>
          </div>
          <Link to="/training" className="btn-primary text-xs py-2 px-3 flex-shrink-0">
            <Play className="w-3.5 h-3.5" />
            Start Training
          </Link>
        </div>
      )}

      {/* Hospital cards */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {[1, 2, 3].map(i => (
            <div key={i} className="glass-card p-5 space-y-3">
              <div className="flex items-center gap-3">
                <div className="skeleton w-10 h-10 rounded-xl" />
                <div className="space-y-1.5">
                  <div className="skeleton h-4 w-28" />
                  <div className="skeleton h-3 w-20" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2.5">
                {[1,2,3,4].map(j => <div key={j} className="skeleton h-14 rounded-xl" />)}
              </div>
            </div>
          ))}
        </div>
      ) : error ? (
        <div className="glass-card p-8 text-center">
          <AlertCircle className="w-8 h-8 text-rose-400 mx-auto mb-2" />
          <p className="text-rose-400">{error}</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {hospitals.map(h => <HospitalCard key={h.client_id} hospital={h} />)}
          {hospitals.length === 0 && (
            <div className="col-span-3 glass-card p-12 text-center">
              <Hospital className="w-12 h-12 text-slate-700 mx-auto mb-4" />
              <p className="text-slate-500">
                No hospital clients found. Start a training session to initialize clients.
              </p>
            </div>
          )}
        </div>
      )}

      {/* Summary row */}
      {hasTrainingData && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: 'Total Clients', value: hospitals.length },
            { label: 'Total Samples', value: hospitals.reduce((a, h) => a + (h.num_samples || 0), 0).toLocaleString() },
            { label: 'Avg Accuracy', value: (() => { const accs = hospitals.map(h => h.local_accuracy).filter(a => a != null); return accs.length ? `${(accs.reduce((a,b)=>a+b,0)/accs.length*100).toFixed(1)}%` : '—' })() },
            { label: 'Suspicious', value: hospitals.filter(h => h.anomaly_status === 'suspicious').length },
          ].map(({ label, value }) => (
            <div key={label} className="glass-card p-3 text-center">
              <p className="text-[11px] text-slate-500 uppercase tracking-wider mb-1">{label}</p>
              <p className="text-xl font-bold text-slate-200">{value}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
