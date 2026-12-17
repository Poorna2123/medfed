import { useEffect, useState } from 'react'
import { experimentsAPI } from '../services/api'
import StatusBadge from '../components/StatusBadge'
import { FlaskConical, Play, RefreshCw, Download, AlertCircle } from 'lucide-react'

const EXPERIMENT_TYPES = [
  { id: 'fedavg_vs_fedprox', label: 'FedAvg vs FedProx', desc: 'Compare both aggregation strategies' },
  { id: 'dp_comparison', label: 'DP On vs Off', desc: 'Measure privacy-utility tradeoff' },
  { id: 'malicious_client', label: 'Malicious Client Detection', desc: 'Anomaly detection effectiveness' },
  { id: 'client_scaling', label: 'Client Scaling', desc: 'Performance with 3 vs 5 clients' },
]

export default function Experiments() {
  const [experiments, setExperiments] = useState([])
  const [loading, setLoading] = useState(true)
  const [runLoading, setRunLoading] = useState(false)
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    name: '', experiment_type: 'fedavg_vs_fedprox', dataset_type: 'tabular',
    num_rounds: 5, num_clients: 3, local_epochs: 2, batch_size: 32, learning_rate: 0.001,
  })

  const load = async () => {
    setLoading(true)
    try {
      const res = await experimentsAPI.list()
      setExperiments(res.data.experiments || [])
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleRun = async () => {
    if (!form.name) { setError('Please provide an experiment name.'); return }
    setError(''); setRunLoading(true)
    try {
      await experimentsAPI.run(form)
      await load()
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to start experiment')
    } finally { setRunLoading(false) }
  }

  const handleExport = (exp) => {
    const blob = new Blob([JSON.stringify(exp, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url; a.download = `experiment_${exp.experiment_id}.json`; a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">Experiments</h1>
          <p className="section-sub">Reproducible federated learning experiments</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Run experiment panel */}
      <div className="glass-card p-5">
        <div className="flex items-center gap-2 mb-4">
          <FlaskConical className="w-4 h-4 text-primary-400" />
          <h2 className="font-semibold text-slate-200">Configure & Run Experiment</h2>
        </div>

        {error && (
          <div className="flex items-center gap-2 bg-rose-900/40 border border-rose-800 text-rose-300 rounded-xl px-3 py-2.5 text-sm mb-4">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-4">
          <div>
            <label className="label">Experiment Name</label>
            <input className="input-field text-sm" placeholder="e.g. FedAvg vs FedProx - Run 1"
              value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} />
          </div>
          <div>
            <label className="label">Experiment Type</label>
            <select className="input-field text-sm" value={form.experiment_type}
              onChange={(e) => setForm((f) => ({ ...f, experiment_type: e.target.value }))}>
              {EXPERIMENT_TYPES.map(({ id, label }) => <option key={id} value={id}>{label}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Dataset</label>
            <select className="input-field text-sm" value={form.dataset_type}
              onChange={(e) => setForm((f) => ({ ...f, dataset_type: e.target.value }))}>
              <option value="tabular">📊 Diabetes (Tabular)</option>
              <option value="image">🫁 Chest X-Ray (Image)</option>
            </select>
          </div>
          <div>
            <label className="label">Rounds per run</label>
            <input type="number" min={1} max={20} className="input-field text-sm" value={form.num_rounds}
              onChange={(e) => setForm((f) => ({ ...f, num_rounds: parseInt(e.target.value) }))} />
          </div>
          <div>
            <label className="label">Clients</label>
            <input type="number" min={2} max={10} className="input-field text-sm" value={form.num_clients}
              onChange={(e) => setForm((f) => ({ ...f, num_clients: parseInt(e.target.value) }))} />
          </div>
          <div>
            <label className="label">Local Epochs</label>
            <input type="number" min={1} max={10} className="input-field text-sm" value={form.local_epochs}
              onChange={(e) => setForm((f) => ({ ...f, local_epochs: parseInt(e.target.value) }))} />
          </div>
        </div>

        {/* Experiment type descriptions */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          {EXPERIMENT_TYPES.map(({ id, label, desc }) => (
            <button key={id} onClick={() => setForm((f) => ({ ...f, experiment_type: id }))}
              className={`text-left p-3 rounded-xl border text-xs transition-all ${form.experiment_type === id ? 'bg-primary-950 border-primary-700' : 'bg-slate-900/50 border-slate-800 hover:border-slate-700'}`}>
              <p className={`font-semibold mb-0.5 ${form.experiment_type === id ? 'text-primary-300' : 'text-slate-300'}`}>{label}</p>
              <p className="text-slate-500">{desc}</p>
            </button>
          ))}
        </div>

        <button onClick={handleRun} disabled={runLoading} className="btn-primary">
          <Play className="w-4 h-4" />
          {runLoading ? 'Starting…' : 'Run Experiment'}
        </button>
      </div>

      {/* Experiment list */}
      <div className="space-y-4">
        <h2 className="font-semibold text-slate-300">Experiment History</h2>
        {loading ? (
          <div className="glass-card p-8 text-center text-slate-600">Loading…</div>
        ) : experiments.length === 0 ? (
          <div className="glass-card p-12 text-center">
            <FlaskConical className="w-10 h-10 text-slate-700 mx-auto mb-3" />
            <p className="text-slate-500">No experiments run yet. Configure and launch one above.</p>
          </div>
        ) : (
          experiments.map((exp) => (
            <div key={exp.experiment_id} className="glass-card p-5">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <h3 className="font-bold text-slate-100">{exp.name}</h3>
                  <p className="text-xs text-slate-500 mt-0.5">
                    {exp.experiment_type} | {exp.config?.dataset_type} | {new Date(exp.created_at).toLocaleString()}
                  </p>
                  <p className="text-xs text-slate-600">by {exp.created_by}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={exp.status} />
                  <button onClick={() => handleExport(exp)} className="btn-secondary text-xs py-1.5 px-3">
                    <Download className="w-3 h-3" />
                    Export JSON
                  </button>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-slate-800">
                      <th className="table-header text-xs">Configuration</th>
                      <th className="table-header text-xs">Session ID</th>
                      <th className="table-header text-xs">Status</th>
                      <th className="table-header text-xs">Rounds</th>
                    </tr>
                  </thead>
                  <tbody>
                    {exp.sessions?.map((s, i) => (
                      <tr key={i} className="border-b border-slate-800/50">
                        <td className="table-cell font-mono text-xs text-slate-400">
                          {Object.entries(s).filter(([k]) => !['session_id','status','current_round'].includes(k)).map(([k,v]) => `${k}=${JSON.stringify(v)}`).join(', ')}
                        </td>
                        <td className="table-cell font-mono text-[10px] text-slate-500">{s.session_id?.slice(0, 8)}…</td>
                        <td className="table-cell"><StatusBadge status={s.status} /></td>
                        <td className="table-cell">{s.current_round ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
