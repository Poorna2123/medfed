import { useEffect, useState } from 'react'
import { securityAPI } from '../services/api'
import StatusBadge from '../components/StatusBadge'
import { ShieldCheck, AlertTriangle, RefreshCw, Lock, Users, Eye, Shield } from 'lucide-react'

export default function Security() {
  const [summary, setSummary] = useState(null)
  const [events, setEvents] = useState([])
  const [clients, setClients] = useState([])
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const [sumRes, evtRes, cliRes] = await Promise.allSettled([
        securityAPI.summary(),
        securityAPI.events(),
        securityAPI.clients(),
      ])
      if (sumRes.status === 'fulfilled') setSummary(sumRes.value.data)
      if (evtRes.status === 'fulfilled') setEvents(evtRes.value.data.events || [])
      if (cliRes.status === 'fulfilled') setClients(cliRes.value.data.clients || [])
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const secCards = summary ? [
    { label: 'Authentication', value: summary.authentication, icon: Users, color: 'text-medical-400 bg-medical-950/40 border-medical-900/40' },
    { label: 'RBAC', value: summary.rbac, icon: Shield, color: 'text-primary-400 bg-primary-950/40 border-primary-900/40' },
    { label: 'Differential Privacy', value: summary.differential_privacy, icon: Lock, color: 'text-cyan-400 bg-cyan-950/40 border-cyan-900/40' },
    { label: 'Secure Aggregation', value: summary.secure_aggregation, icon: ShieldCheck, color: 'text-indigo-400 bg-indigo-950/40 border-indigo-900/40' },
    { label: 'Raw Data Sharing', value: summary.raw_data_shared ? 'YES' : 'NO', icon: Eye, color: summary.raw_data_shared ? 'text-rose-400 bg-rose-950/40 border-rose-900/40' : 'text-medical-400 bg-medical-950/40 border-medical-900/40' },
    { label: 'Anomaly Detection', value: summary.anomaly_detection, icon: AlertTriangle, color: 'text-amber-400 bg-amber-950/40 border-amber-900/40' },
  ] : []

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">Security & Privacy</h1>
          <p className="section-sub">Federated learning security posture and privacy controls</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Security cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {loading ? (
          Array(6).fill(0).map((_, i) => <div key={i} className="skeleton h-24 rounded-2xl" />)
        ) : (
          secCards.map(({ label, value, icon: Icon, color }) => (
            <div key={label} className={`rounded-2xl border p-4 ${color} flex flex-col items-center text-center gap-2`}>
              <Icon className="w-5 h-5" />
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide leading-tight">{label}</p>
              <p className="font-bold text-slate-100 text-sm">{value}</p>
            </div>
          ))
        )}
      </div>

      {/* Summary note */}
      <div className="glass-card p-4 flex items-center gap-3">
        <ShieldCheck className="w-5 h-5 text-medical-400 flex-shrink-0" />
        <div>
          <p className="text-sm font-semibold text-slate-200">Privacy Architecture</p>
          <p className="text-xs text-slate-400">
            Raw patient data <strong className="text-medical-400">never</strong> leaves the simulated hospital environment.
            Only protected model updates (with DP noise) are transmitted to the aggregation server.
            This is an academic simulation — see documentation for production recommendations.
          </p>
        </div>
      </div>

      {/* Client security status */}
      <div className="glass-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800">
          <h2 className="font-semibold text-slate-200">Client Security Status</h2>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-800">
              <th className="table-header">Hospital</th>
              <th className="table-header">Anomaly Status</th>
              <th className="table-header">Anomaly Score</th>
              <th className="table-header">Privacy</th>
              <th className="table-header">Simulation</th>
            </tr>
          </thead>
          <tbody>
            {clients.map((c) => (
              <tr key={c.client_id} className="border-b border-slate-800/50 hover:bg-slate-900/30">
                <td className="table-cell font-semibold text-slate-200">{c.hospital_name}</td>
                <td className="table-cell"><StatusBadge status={c.anomaly_status} /></td>
                <td className="table-cell">
                  <span className={c.anomaly_score > 2.5 ? 'text-rose-400 font-bold' : 'text-slate-400'}>
                    {c.anomaly_score?.toFixed(3) || '0.000'}
                  </span>
                </td>
                <td className="table-cell">
                  {c.privacy_enabled ? <span className="badge-success">DP Active</span> : <span className="badge-neutral">Off</span>}
                </td>
                <td className="table-cell text-xs text-slate-600">{c.is_malicious_simulation ? '⚠ Malicious Sim' : '—'}</td>
              </tr>
            ))}
            {clients.length === 0 && (
              <tr><td colSpan={5} className="text-center text-slate-600 py-6 text-sm">No client data available.</td></tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Security events */}
      <div className="glass-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="font-semibold text-slate-200">Security Events</h2>
          <span className="badge-warning">{events.length} events</span>
        </div>
        {events.length === 0 ? (
          <div className="text-center text-slate-600 py-8 text-sm">
            <ShieldCheck className="w-8 h-8 mx-auto mb-2 opacity-30" />
            No security events recorded.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800">
                  <th className="table-header">Hospital</th>
                  <th className="table-header">Round</th>
                  <th className="table-header">Update Norm</th>
                  <th className="table-header">Anomaly Score</th>
                  <th className="table-header">Status</th>
                  <th className="table-header">Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {events.map((e, i) => (
                  <tr key={i} className="border-b border-slate-800/50 hover:bg-slate-900/30">
                    <td className="table-cell font-semibold">{e.hospital_name || `Client ${e.client_id}`}</td>
                    <td className="table-cell">{e.round_num}</td>
                    <td className="table-cell font-mono text-xs">{e.update_norm?.toFixed(4)}</td>
                    <td className="table-cell">
                      <span className="text-rose-400 font-bold">{e.anomaly_score?.toFixed(3)}</span>
                    </td>
                    <td className="table-cell"><span className="badge-danger">Anomalous</span></td>
                    <td className="table-cell text-xs text-slate-500">{new Date(e.timestamp).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="text-[10px] text-slate-600 px-5 py-2 border-t border-slate-800">
          ⚠ Simulated anomaly detection for academic demonstration. Does not represent real cyberattack detection.
        </p>
      </div>
    </div>
  )
}
