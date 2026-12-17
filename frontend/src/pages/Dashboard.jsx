import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { dashboardAPI, hospitalsAPI } from '../services/api'
import StatCard from '../components/StatCard'
import ChartCard from '../components/ChartCard'
import StatusBadge from '../components/StatusBadge'
import { Hospital, Users, RefreshCw, Target, Shield, Lock, AlertTriangle, Wifi, ArrowRight, Play } from 'lucide-react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, Cell,
} from 'recharts'

const CHART_COLORS = ['#6366f1', '#22c55e', '#f59e0b', '#f43f5e', '#06b6d4', '#a855f7']

const tooltipStyle = {
  contentStyle: { backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '12px', padding: '8px 12px' },
  labelStyle: { color: '#94a3b8', fontSize: 12 },
  itemStyle: { fontSize: 12 },
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [hospitals, setHospitals] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  const load = async () => {
    try {
      const [sumRes, metRes, hospRes] = await Promise.allSettled([
        dashboardAPI.summary(),
        dashboardAPI.metrics(),
        hospitalsAPI.list(),
      ])
      if (sumRes.status === 'fulfilled') setSummary(sumRes.value.data)
      if (metRes.status === 'fulfilled') setMetrics(metRes.value.data)
      if (hospRes.status === 'fulfilled') setHospitals(hospRes.value.data.hospitals || [])
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  useEffect(() => { load() }, [])

  const handleRefresh = () => { setRefreshing(true); load() }

  const roundMetrics = metrics?.round_metrics || []
  const clientMetrics = metrics?.client_metrics || []

  // Build per-client accuracy chart data
  const clientChartData = {}
  clientMetrics.forEach((cm) => {
    const key = `round_${cm.round_num}`
    if (!clientChartData[key]) clientChartData[key] = { round: cm.round_num }
    clientChartData[key][cm.hospital_name || `Client ${cm.client_id}`] = +(cm.local_accuracy * 100).toFixed(2)
  })
  const clientData = Object.values(clientChartData).sort((a, b) => a.round - b.round)
  const hospitalNames = [...new Set(clientMetrics.map((cm) => cm.hospital_name || `Client ${cm.client_id}`))]

  const hasData = roundMetrics.length > 0

  return (
    <div className="animate-fade-in space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">MedFed Dashboard</h1>
          <p className="section-sub">Simulated Federated Healthcare Environment</p>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={handleRefresh} disabled={refreshing} className="btn-secondary text-sm py-2 px-3">
            <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <Link to="/training" className="btn-primary text-sm py-2 px-4">
            <Play className="w-4 h-4" />
            Start Training
          </Link>
        </div>
      </div>

      {/* Disclaimer */}
      <div className="bg-primary-950/30 border border-primary-900/40 rounded-2xl px-4 py-3 flex items-center justify-between">
        <p className="text-xs text-primary-300">
          <span className="font-semibold">Raw Patient Data Shared:</span>{' '}
          <span className="text-medical-400 font-bold">NO</span>
          <span className="mx-3 text-slate-600">|</span>
          Simulated Federated Healthcare Environment — For Educational and Research Purposes Only
        </p>
        <span className="badge-success text-[10px]">Privacy Active</span>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Hospitals" value={summary?.total_hospitals ?? '—'} icon={Hospital} color="primary" loading={loading} sub="Simulated clients" />
        <StatCard title="Active Clients" value={summary?.active_clients ?? '—'} icon={Users} color="green" loading={loading} sub="Connected & ready" />
        <StatCard title="Federated Rounds" value={summary?.federated_rounds ?? '—'} icon={RefreshCw} color="cyan" loading={loading} sub={hasData ? 'Rounds completed' : 'Run training to start'} />
        <StatCard
          title="Global Accuracy"
          value={summary?.global_accuracy != null ? `${(summary.global_accuracy * 100).toFixed(1)}%` : '—'}
          icon={Target}
          color={summary?.global_accuracy > 0.8 ? 'green' : 'primary'}
          loading={loading}
          sub="Latest round"
        />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Privacy" value={summary?.dp_enabled !== false ? 'Enabled' : 'Disabled'} icon={Shield} color="green" loading={loading} />
        <StatCard title="Secure Aggregation" value={summary?.secure_aggregation !== false ? 'Enabled' : 'Disabled'} icon={Lock} color="cyan" loading={loading} />
        <StatCard title="Suspicious Clients" value={summary?.suspicious_clients ?? '0'} icon={AlertTriangle} color={summary?.suspicious_clients > 0 ? 'red' : 'green'} loading={loading} />
        <StatCard
          title="Communication"
          value={summary?.communication_bytes ? `${(summary.communication_bytes / 1024 / 1024).toFixed(1)} MB` : '0 MB'}
          icon={Wifi}
          color="violet"
          loading={loading}
          sub="Total bytes transferred"
        />
      </div>

      {/* Charts */}
      {!hasData ? (
        <div className="glass-card p-12 text-center">
          <RefreshCw className="w-12 h-12 text-slate-700 mx-auto mb-4" />
          <h3 className="text-lg font-bold text-slate-400 mb-2">No Training Results Available</h3>
          <p className="text-slate-500 text-sm mb-6">Start a federated training session to see performance metrics here.</p>
          <Link to="/training" className="btn-primary">
            <Play className="w-4 h-4" />
            Start Federated Training
          </Link>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Accuracy over rounds */}
            <ChartCard title="Global Accuracy vs Round" subtitle="Federated model performance">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={roundMetrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round_num" stroke="#475569" tick={{ fontSize: 11 }} label={{ value: 'Round', position: 'insideBottom', offset: -2, fill: '#475569', fontSize: 11 }} />
                  <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} formatter={(v) => `${(v * 100).toFixed(2)}%`} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="global_accuracy" name="Accuracy" stroke="#6366f1" strokeWidth={2.5} dot={false} activeDot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            {/* Loss over rounds */}
            <ChartCard title="Global Loss vs Round" subtitle="Cross-entropy loss convergence">
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={roundMetrics}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round_num" stroke="#475569" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="global_loss" name="Loss" stroke="#f43f5e" strokeWidth={2.5} dot={false} activeDot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </ChartCard>

            {/* Client accuracy */}
            {clientData.length > 0 && (
              <ChartCard title="Client Accuracy per Round" subtitle="Local model performance per hospital">
                <ResponsiveContainer width="100%" height={220}>
                  <LineChart data={clientData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="round" stroke="#475569" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} stroke="#475569" tick={{ fontSize: 11 }} />
                    <Tooltip {...tooltipStyle} formatter={(v) => `${v}%`} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    {hospitalNames.map((name, i) => (
                      <Line key={name} type="monotone" dataKey={name} stroke={CHART_COLORS[i % CHART_COLORS.length]} strokeWidth={2} dot={false} />
                    ))}
                  </LineChart>
                </ResponsiveContainer>
              </ChartCard>
            )}

            {/* Anomaly scores */}
            <ChartCard title="Client Anomaly Scores" subtitle="Higher score = more suspicious update">
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={clientMetrics.slice(-12)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="round_num" stroke="#475569" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#475569" tick={{ fontSize: 11 }} />
                  <Tooltip {...tooltipStyle} />
                  <Bar dataKey="anomaly_score" name="Anomaly Score" radius={[4, 4, 0, 0]}>
                    {clientMetrics.slice(-12).map((entry, i) => (
                      <Cell key={i} fill={entry.is_anomalous ? '#f43f5e' : '#6366f1'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>
        </>
      )}

      {/* Hospital quick view */}
      <ChartCard title="Hospital Network Status" subtitle="Simulated federated clients">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-800">
                <th className="table-header">Hospital</th>
                <th className="table-header">Status</th>
                <th className="table-header">Samples</th>
                <th className="table-header">Round</th>
                <th className="table-header">Accuracy</th>
                <th className="table-header">Anomaly</th>
                <th className="table-header"></th>
              </tr>
            </thead>
            <tbody>
              {hospitals.map((h) => (
                <tr key={h.client_id} className="border-b border-slate-800/50 hover:bg-slate-900/30">
                  <td className="table-cell font-semibold text-slate-200">{h.hospital_name}</td>
                  <td className="table-cell"><StatusBadge status={h.status} /></td>
                  <td className="table-cell">{h.num_samples?.toLocaleString() || '—'}</td>
                  <td className="table-cell">{h.current_round || '—'}</td>
                  <td className="table-cell">{h.local_accuracy != null ? `${(h.local_accuracy * 100).toFixed(1)}%` : '—'}</td>
                  <td className="table-cell">
                    {h.anomaly_status === 'suspicious'
                      ? <span className="badge-danger">Suspicious</span>
                      : <span className="badge-success">Normal</span>}
                  </td>
                  <td className="table-cell">
                    <Link to={`/hospitals`} className="text-primary-400 hover:text-primary-300 text-xs flex items-center gap-1">
                      View <ArrowRight className="w-3 h-3" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {hospitals.length === 0 && (
            <p className="text-center text-slate-600 py-6 text-sm">No hospital data available.</p>
          )}
        </div>
      </ChartCard>
    </div>
  )
}
