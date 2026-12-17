import { useState, useEffect, useRef, useCallback } from 'react'
import { trainingAPI, hospitalsAPI } from '../services/api'
import { createTrainingSocket } from '../services/websocket'
import TrainingProgress from '../components/TrainingProgress'
import ChartCard from '../components/ChartCard'
import StatusBadge from '../components/StatusBadge'
import { Play, Square, Settings, CheckCircle, AlertTriangle, RefreshCw, Info } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'

const tooltipStyle = {
  contentStyle: { backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '12px' },
  labelStyle: { color: '#94a3b8', fontSize: 12 },
  itemStyle: { fontSize: 12 },
}

const DEFAULT_CONFIG = {
  dataset_type: 'tabular',
  strategy: 'fedavg',
  num_clients: 3,
  num_rounds: 10,
  local_epochs: 2,
  batch_size: 32,
  learning_rate: 0.001,
  dp_enabled: false,
  dp_noise_multiplier: 1.0,
  dp_max_grad_norm: 10.0,
  dp_delta: 0.00001,
  secure_aggregation: true,
  anomaly_detection: true,
  fedprox_mu: 0.01,
  simulate_malicious: false,
  malicious_client_id: 2,
  partition_strategy: 'iid',
}

export default function FederatedTraining() {
  const [config, setConfig] = useState(DEFAULT_CONFIG)
  const [session, setSession] = useState(null)
  const [hospitals, setHospitals] = useState([])
  const [liveRounds, setLiveRounds] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [wsConnected, setWsConnected] = useState(false)
  const wsRef = useRef(null)
  const pollRef = useRef(null)
  const sessionIdRef = useRef(null)

  useEffect(() => {
    hospitalsAPI.list().then((r) => setHospitals(r.data.hospitals || [])).catch(() => {})
    return () => {
      wsRef.current?.close()
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [])

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const startPolling = useCallback((sid) => {
    stopPolling()
    pollRef.current = setInterval(async () => {
      try {
        const res = await trainingAPI.status(sid)
        const data = res.data
        setSession(data)
        const rounds = (data.round_metrics || []).filter(r => r.global_accuracy != null && r.type !== 'final_test')
        if (rounds.length > 0) setLiveRounds(rounds)
        // Also refresh hospitals
        hospitalsAPI.list().then(r => setHospitals(r.data.hospitals || [])).catch(() => {})
        if (['completed', 'failed', 'stopped'].includes(data.status)) {
          stopPolling()
        }
      } catch (e) {
        // Swallow polling errors silently
      }
    }, 3000)
  }, [stopPolling])

  const connectWs = useCallback((sid) => {
    wsRef.current?.close()
    setWsConnected(false)
    try {
      const sock = createTrainingSocket(sid, {
        onOpen: () => setWsConnected(true),
        onClose: () => setWsConnected(false),
        onMessage: (data) => {
          if (data.type === 'update') {
            setSession(prev => ({ ...(prev || {}), ...data }))
            if (data.round_metrics?.length > 0) setLiveRounds(data.round_metrics)
          }
          if (data.type === 'finished') {
            trainingAPI.status(sid).then(r => {
              setSession(r.data)
              const rounds = (r.data.round_metrics || []).filter(r => r.global_accuracy != null && r.type !== 'final_test')
              if (rounds.length > 0) setLiveRounds(rounds)
            }).catch(() => {})
          }
        },
        onError: () => setWsConnected(false),
      })
      wsRef.current = sock
    } catch (e) {
      // WebSocket not critical — polling covers it
    }
  }, [])

  const handleStart = async () => {
    setError('')
    setLoading(true)
    setLiveRounds([])
    setSession(null)
    stopPolling()

    try {
      const res = await trainingAPI.start(config)
      const sid = res.data.session_id
      sessionIdRef.current = sid
      setSession({
        session_id: sid,
        status: 'preparing',
        current_round: 0,
        total_rounds: config.num_rounds,
        round_metrics: [],
        client_metrics: [],
        security_events: [],
        dataset_type: config.dataset_type,
        strategy: config.strategy,
        dp_enabled: config.dp_enabled,
        secure_aggregation: config.secure_aggregation,
      })
      connectWs(sid)
      startPolling(sid)
    } catch (e) {
      const detail = e.response?.data?.detail
      if (typeof detail === 'string') {
        setError(detail)
      } else if (Array.isArray(detail)) {
        // Pydantic validation errors
        setError(detail.map(d => `${d.loc?.join('.')}: ${d.msg}`).join('; '))
      } else {
        setError('Failed to start training. Check backend logs.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handleStop = async () => {
    const sid = sessionIdRef.current || session?.session_id
    if (!sid) return
    try {
      await trainingAPI.stop(sid)
      setSession(prev => prev ? { ...prev, status: 'stopped' } : prev)
      stopPolling()
    } catch {}
  }

  const handleReset = () => {
    stopPolling()
    wsRef.current?.close()
    setSession(null)
    setLiveRounds([])
    setError('')
    sessionIdRef.current = null
  }

  const isRunning = ['training', 'preparing'].includes(session?.status)
  const isDone = ['completed', 'stopped', 'failed'].includes(session?.status)

  const set = (k, v) => setConfig(c => ({ ...c, [k]: v }))

  const finalRound = liveRounds[liveRounds.length - 1]
  const finalTest = (session?.round_metrics || []).find(r => r.type === 'final_test')

  return (
    <div className="animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="section-title">Federated Training</h1>
          <p className="section-sub">Configure and launch the federated learning pipeline</p>
        </div>
        <div className="flex items-center gap-2">
          {wsConnected && (
            <span className="badge-success text-xs flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse" />
              Live
            </span>
          )}
          {session && (
            <button onClick={handleReset} className="btn-secondary text-sm py-2 px-3">
              <RefreshCw className="w-4 h-4" />
              Reset
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* ── Config Panel ─────────────────────────────── */}
        <div className="xl:col-span-1 space-y-4">
          <div className="glass-card p-5">
            <div className="flex items-center gap-2 mb-5">
              <Settings className="w-4 h-4 text-primary-400" />
              <h2 className="font-semibold text-slate-200">Training Configuration</h2>
            </div>

            {error && (
              <div className="bg-rose-950/50 border border-rose-800 text-rose-300 rounded-xl px-3 py-2.5 text-sm mb-4 flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {/* Dataset */}
            <div className="mb-4">
              <label className="label">Dataset</label>
              <div className="flex gap-2">
                {['tabular', 'image'].map(dt => (
                  <button key={dt} onClick={() => set('dataset_type', dt)} disabled={isRunning}
                    className={`flex-1 py-2.5 rounded-xl text-sm font-semibold border transition-all disabled:opacity-50 ${config.dataset_type === dt ? 'bg-primary-950 border-primary-700 text-primary-300' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-600'}`}>
                    {dt === 'tabular' ? '📊 Diabetes' : '🫁 Chest X-Ray'}
                  </button>
                ))}
              </div>
            </div>

            {/* Algorithm */}
            <div className="mb-4">
              <label className="label">Algorithm</label>
              <div className="flex gap-2">
                {['fedavg', 'fedprox'].map(s => (
                  <button key={s} onClick={() => set('strategy', s)} disabled={isRunning}
                    className={`flex-1 py-2.5 rounded-xl text-sm font-bold border transition-all uppercase disabled:opacity-50 ${config.strategy === s ? 'bg-primary-950 border-primary-700 text-primary-300' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-600'}`}>
                    {s}
                  </button>
                ))}
              </div>
            </div>

            {/* Sliders */}
            {[
              { k: 'num_clients', label: 'Clients', min: 2, max: 5, step: 1 },
              { k: 'num_rounds', label: 'Rounds', min: 1, max: 20, step: 1 },
              { k: 'local_epochs', label: 'Local Epochs', min: 1, max: 10, step: 1 },
              { k: 'batch_size', label: 'Batch Size', min: 16, max: 128, step: 16 },
              { k: 'learning_rate', label: 'Learning Rate', min: 0.0001, max: 0.01, step: 0.0001 },
            ].map(({ k, label, min, max, step }) => (
              <div key={k} className="mb-3">
                <div className="flex justify-between mb-1">
                  <label className="label mb-0 text-xs">{label}</label>
                  <span className="text-xs text-primary-400 font-mono font-semibold">
                    {k === 'learning_rate' ? config[k].toFixed(4) : config[k]}
                  </span>
                </div>
                <input type="range" min={min} max={max} step={step} value={config[k]}
                  disabled={isRunning}
                  onChange={e => set(k, step < 1 ? parseFloat(e.target.value) : parseInt(e.target.value))}
                  className="w-full accent-primary-500 cursor-pointer disabled:opacity-50" />
              </div>
            ))}

            {/* Toggles */}
            <div className="space-y-2.5 mt-4 pt-4 border-t border-slate-800/60">
              {[
                { k: 'dp_enabled', label: '🔐 Differential Privacy' },
                { k: 'secure_aggregation', label: '🛡 Secure Aggregation' },
                { k: 'anomaly_detection', label: '🚨 Anomaly Detection' },
                { k: 'simulate_malicious', label: '⚠ Simulate Malicious Client' },
              ].map(({ k, label }) => (
                <label key={k} className={`flex items-center justify-between cursor-pointer ${isRunning ? 'opacity-50 pointer-events-none' : ''}`}>
                  <span className="text-sm text-slate-300">{label}</span>
                  <div className={`relative w-10 h-5 rounded-full transition-colors ${config[k] ? 'bg-primary-600' : 'bg-slate-700'}`}
                    onClick={() => !isRunning && set(k, !config[k])}>
                    <div className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full shadow transition-transform ${config[k] ? 'translate-x-5' : ''}`} />
                  </div>
                </label>
              ))}
            </div>

            {/* DP params when enabled */}
            {config.dp_enabled && (
              <div className="mt-3 bg-slate-900/60 rounded-xl p-3 border border-slate-800 space-y-2">
                <div className="flex items-center gap-1.5 mb-2">
                  <Info className="w-3.5 h-3.5 text-primary-400" />
                  <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">DP Parameters</p>
                </div>
                {[
                  { k: 'dp_noise_multiplier', label: 'Noise σ', min: 0.1, max: 5, step: 0.1 },
                  { k: 'dp_max_grad_norm', label: 'Max Grad Norm', min: 1, max: 50, step: 1 },
                ].map(({ k, label, min, max, step }) => (
                  <div key={k}>
                    <div className="flex justify-between">
                      <span className="text-xs text-slate-500">{label}</span>
                      <span className="text-xs text-primary-400 font-mono">{config[k]}</span>
                    </div>
                    <input type="range" min={min} max={max} step={step} value={config[k]}
                      disabled={isRunning}
                      onChange={e => set(k, parseFloat(e.target.value))}
                      className="w-full accent-primary-500 cursor-pointer" />
                  </div>
                ))}
                <p className="text-[10px] text-amber-500/70 mt-1">
                  DP may reduce accuracy. Disable for best performance demos.
                </p>
              </div>
            )}

            {/* Action buttons */}
            <div className="mt-5 flex gap-2">
              <button onClick={handleStart}
                disabled={isRunning || loading}
                className="btn-primary flex-1 justify-center">
                {loading ? (
                  <><RefreshCw className="w-4 h-4 animate-spin" />Starting…</>
                ) : isRunning ? (
                  <><RefreshCw className="w-4 h-4 animate-spin" />Training…</>
                ) : (
                  <><Play className="w-4 h-4" />Start Training</>
                )}
              </button>
              {isRunning && (
                <button onClick={handleStop} className="btn-danger px-3" title="Stop training">
                  <Square className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>
        </div>

        {/* ── Right Panel ──────────────────────────────── */}
        <div className="xl:col-span-2 space-y-5">
          {!session ? (
            <div className="glass-card p-12 text-center">
              <Play className="w-12 h-12 text-slate-700 mx-auto mb-4" />
              <h3 className="text-lg font-bold text-slate-400 mb-2">Ready to Train</h3>
              <p className="text-slate-500 text-sm max-w-sm mx-auto">
                Configure the parameters on the left and click <strong className="text-slate-300">Start Training</strong>.
              </p>
              <div className="mt-5 bg-slate-900/50 rounded-xl p-3 border border-slate-800 text-xs text-slate-500 text-left space-y-1 max-w-sm mx-auto">
                <p className="font-semibold text-slate-400 mb-1">Quick guide:</p>
                <p>📊 Diabetes → readmission prediction (fast)</p>
                <p>🫁 Chest X-Ray → pneumonia classification (slower)</p>
                <p>🔐 Enable DP only for privacy experiments</p>
                <p>⚠ Malicious client shows anomaly detection</p>
              </div>
            </div>
          ) : (
            <>
              {/* Status card */}
              <div className="glass-card p-5">
                <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
                  <h2 className="font-semibold text-slate-200">Training Status</h2>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={session.status} />
                    {session.status === 'failed' && session.error && (
                      <span className="text-xs text-rose-400 bg-rose-950/40 border border-rose-900/40 rounded-lg px-2 py-1">
                        {session.error.slice(0, 80)}
                      </span>
                    )}
                  </div>
                </div>

                <TrainingProgress
                  rounds={session.current_round || 0}
                  totalRounds={session.total_rounds || config.num_rounds}
                  clients={hospitals}
                  status={session.status}
                />

                {/* Config summary */}
                <div className="flex flex-wrap gap-2 mt-4 pt-3 border-t border-slate-800/60">
                  {[
                    { label: session.strategy?.toUpperCase(), color: 'badge-info' },
                    { label: session.dataset_type === 'tabular' ? '📊 Diabetes' : '🫁 X-Ray', color: 'badge-neutral' },
                    { label: session.dp_enabled ? '🔐 DP On' : '🔓 DP Off', color: session.dp_enabled ? 'badge-success' : 'badge-neutral' },
                    { label: session.secure_aggregation ? '🛡 SecAgg' : 'No SecAgg', color: session.secure_aggregation ? 'badge-success' : 'badge-neutral' },
                  ].map(({ label, color }) => (
                    <span key={label} className={`${color} text-xs`}>{label}</span>
                  ))}
                </div>
              </div>

              {/* Live accuracy chart */}
              {liveRounds.length > 0 && (
                <ChartCard title="Live Training Metrics" subtitle="Updates after each federated round">
                  <ResponsiveContainer width="100%" height={230}>
                    <LineChart data={liveRounds}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="round_num" stroke="#475569" tick={{ fontSize: 11 }} label={{ value: 'Round', position: 'insideBottom', offset: -2, fill: '#475569', fontSize: 11 }} />
                      <YAxis yAxisId="acc" domain={[0, 1]} tickFormatter={v => `${(v*100).toFixed(0)}%`} stroke="#475569" tick={{ fontSize: 11 }} />
                      <YAxis yAxisId="loss" orientation="right" stroke="#475569" tick={{ fontSize: 11 }} />
                      <Tooltip {...tooltipStyle} formatter={(v, n) => n === 'Accuracy' ? `${(v*100).toFixed(2)}%` : v?.toFixed(4)} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Line yAxisId="acc" type="monotone" dataKey="global_accuracy" name="Accuracy" stroke="#6366f1" strokeWidth={2.5} dot={{ r: 3 }} activeDot={{ r: 5 }} />
                      <Line yAxisId="loss" type="monotone" dataKey="global_loss" name="Loss" stroke="#f43f5e" strokeWidth={2} dot={{ r: 3 }} activeDot={{ r: 5 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </ChartCard>
              )}

              {/* Security events */}
              {(session.security_events?.length > 0) && (
                <div className="glass-card p-5">
                  <h3 className="font-semibold text-slate-200 mb-3 flex items-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-amber-400" />
                    Security Events (Simulation)
                  </h3>
                  <div className="space-y-2">
                    {session.security_events.slice(-5).map((e, i) => (
                      <div key={i} className="flex items-center justify-between bg-rose-900/20 border border-rose-900/40 rounded-xl px-3 py-2.5 text-xs">
                        <span className="text-rose-300 font-semibold">
                          {e.hospital_name || `Client ${e.client_id}`} — Anomalous Update
                        </span>
                        <span className="text-slate-500">
                          Round {e.round_num} | Score: {typeof e.anomaly_score === 'number' ? e.anomaly_score.toFixed(2) : '—'}
                        </span>
                      </div>
                    ))}
                  </div>
                  <p className="text-[10px] text-slate-600 mt-2">Simulated anomaly detection — academic demonstration only</p>
                </div>
              )}

              {/* Final results */}
              {session.status === 'completed' && (finalRound || finalTest) && (
                <div className="glass-card p-5">
                  <div className="flex items-center gap-2 mb-4">
                    <CheckCircle className="w-5 h-5 text-green-400" />
                    <h3 className="font-semibold text-slate-200">Training Complete — Final Results</h3>
                  </div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {[
                      { label: 'Accuracy', value: finalTest?.test_accuracy ?? finalRound?.global_accuracy },
                      { label: 'F1 Score', value: finalTest?.test_f1 ?? finalRound?.global_f1 },
                      { label: 'Precision', value: finalTest?.test_precision ?? finalRound?.global_precision },
                      { label: 'Recall', value: finalTest?.test_recall ?? finalRound?.global_recall },
                    ].map(({ label, value }) => (
                      <div key={label} className="bg-slate-900/60 border border-slate-800 rounded-xl p-3 text-center">
                        <p className="text-xs text-slate-500 mb-1">{label}</p>
                        <p className="text-xl font-bold text-green-400">
                          {value != null ? `${(value * 100).toFixed(1)}%` : '—'}
                        </p>
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-slate-500 mt-3 text-center">
                    Model saved and ready for predictions in the Predictions page.
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
