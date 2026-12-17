import { useEffect, useState } from 'react'
import { analyticsAPI } from '../services/api'
import ChartCard from '../components/ChartCard'
import MetricCard from '../components/MetricCard'
import { RefreshCw, BarChart3 } from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer, BarChart, Bar,
} from 'recharts'

const tooltipStyle = {
  contentStyle: { backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '12px' },
  labelStyle: { color: '#94a3b8', fontSize: 12 },
  itemStyle: { fontSize: 12 },
}

export default function Analytics() {
  const [perf, setPerf] = useState(null)
  const [comm, setComm] = useState(null)
  const [comparison, setComparison] = useState(null)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const [pRes, cRes, compRes] = await Promise.allSettled([
        analyticsAPI.performance(),
        analyticsAPI.communication(),
        analyticsAPI.comparison(),
      ])
      if (pRes.status === 'fulfilled') setPerf(pRes.value.data)
      if (cRes.status === 'fulfilled') setComm(cRes.value.data)
      if (compRes.status === 'fulfilled') setComparison(compRes.value.data)
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const rounds = perf?.round_metrics || []
  const finalTest = perf?.final_test_metrics

  // Build per-client chart data
  const clientPerf = perf?.client_performance || []
  const clientChartData = {}
  clientPerf.forEach((client) => {
    client.rounds.forEach(({ round, accuracy }) => {
      if (!clientChartData[round]) clientChartData[round] = { round }
      clientChartData[round][client.hospital_name || `Client ${client.client_id}`] = accuracy != null ? +(accuracy * 100).toFixed(2) : null
    })
  })
  const clientData = Object.values(clientChartData).sort((a, b) => a.round - b.round)
  const clientNames = clientPerf.map((c) => c.hospital_name || `Client ${c.client_id}`)
  const COLORS = ['#6366f1', '#22c55e', '#f59e0b']

  // Communication per round
  const commData = comm?.sessions?.flatMap((s) => s.per_round_bytes) || []

  const noData = !perf?.available

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">Performance Analytics</h1>
          <p className="section-sub">Federated model metrics and experiment comparisons</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {noData ? (
        <div className="glass-card p-12 text-center">
          <BarChart3 className="w-12 h-12 text-slate-700 mx-auto mb-4" />
          <p className="text-slate-400 font-semibold">{perf?.message || 'No training results. Run a federated training session.'}</p>
        </div>
      ) : (
        <>
          {/* Final metrics */}
          {finalTest && (
            <div>
              <h2 className="font-semibold text-slate-300 mb-3">Final Test Set Performance</h2>
              <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
                <MetricCard label="Accuracy" value={finalTest.test_accuracy} good={finalTest.test_accuracy > 0.8} />
                <MetricCard label="F1 Score" value={finalTest.test_f1} good={finalTest.test_f1 > 0.75} />
                <MetricCard label="Precision" value={finalTest.test_precision} good />
                <MetricCard label="Recall" value={finalTest.test_recall} good />
                <MetricCard label="ROC-AUC" value={finalTest.test_roc_auc} good />
                <MetricCard label="Loss" value={finalTest.test_loss?.toFixed(4)} neutral />
              </div>
            </div>
          )}

          {/* Charts row 1 */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard title="Global Accuracy vs Round">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={rounds}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round_num" stroke="#475569" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v*100).toFixed(0)}%`} stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} formatter={(v) => `${(v*100).toFixed(2)}%`} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="global_accuracy" name="Accuracy" stroke="#6366f1" strokeWidth={2.5} dot={false} />
                  {rounds[0]?.global_f1 != null && <Line type="monotone" dataKey="global_f1" name="F1" stroke="#22c55e" strokeWidth={2} dot={false} />}
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title="Global Loss vs Round">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={rounds}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round_num" stroke="#475569" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="global_loss" name="Loss" stroke="#f43f5e" strokeWidth={2.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* Client accuracy */}
          {clientData.length > 0 && (
            <ChartCard title="Client Accuracy per Round" subtitle="Local model performance per simulated hospital">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={clientData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round" stroke="#475569" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} formatter={(v) => `${v}%`} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {clientNames.map((name, i) => (
                    <Line key={name} type="monotone" dataKey={name} stroke={COLORS[i % COLORS.length]} strokeWidth={2} dot={false} />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* Communication overhead */}
          {commData.length > 0 && (
            <ChartCard title="Communication Overhead" subtitle="Bytes transmitted per round (actual model serialization size)">
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={commData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round" stroke="#475569" tick={{ fontSize: 11 }} />
                  <YAxis tickFormatter={(v) => `${(v/1024).toFixed(0)}KB`} stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} formatter={(v) => `${(v/1024).toFixed(1)} KB`} />
                  <Bar dataKey="bytes" name="Bytes" fill="#6366f1" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          )}

          {/* FedAvg vs FedProx comparison */}
          <div className="glass-card overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-800">
              <h2 className="font-semibold text-slate-200">FedAvg vs FedProx Comparison</h2>
              <p className="text-xs text-slate-500 mt-0.5">Run both strategies to populate this comparison</p>
            </div>
            {!comparison?.available ? (
              <p className="text-center text-slate-600 py-8 text-sm">Run FedAvg and FedProx training sessions to compare results.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-slate-800">
                      <th className="table-header">Metric</th>
                      <th className="table-header text-primary-400">FedAvg</th>
                      <th className="table-header text-indigo-400">FedProx</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[
                      { label: 'Accuracy', fa: comparison.fedavg?.accuracy, fp: comparison.fedprox?.accuracy, pct: true },
                      { label: 'F1 Score', fa: comparison.fedavg?.f1, fp: comparison.fedprox?.f1, pct: true },
                      { label: 'Precision', fa: comparison.fedavg?.precision, fp: comparison.fedprox?.precision, pct: true },
                      { label: 'Recall', fa: comparison.fedavg?.recall, fp: comparison.fedprox?.recall, pct: true },
                      { label: 'Loss', fa: comparison.fedavg?.loss, fp: comparison.fedprox?.loss, pct: false },
                      { label: 'Rounds', fa: comparison.fedavg?.rounds, fp: comparison.fedprox?.rounds, pct: false },
                    ].map(({ label, fa, fp, pct }) => (
                      <tr key={label} className="border-b border-slate-800/50">
                        <td className="table-cell font-semibold">{label}</td>
                        <td className="table-cell text-primary-300">{fa != null ? (pct ? `${(fa*100).toFixed(1)}%` : fa) : '—'}</td>
                        <td className="table-cell text-indigo-300">{fp != null ? (pct ? `${(fp*100).toFixed(1)}%` : fp) : '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
