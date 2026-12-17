import { useEffect, useState } from 'react'
import { auditAPI } from '../services/api'
import { ScrollText, RefreshCw, Search } from 'lucide-react'

const actionColor = (action) => {
  if (action?.includes('login')) return 'text-primary-400'
  if (action?.includes('training')) return 'text-medical-400'
  if (action?.includes('predict')) return 'text-cyan-400'
  if (action?.includes('security') || action?.includes('flag')) return 'text-rose-400'
  return 'text-slate-400'
}

export default function AuditLogs() {
  const [logs, setLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('')
  const [limit, setLimit] = useState(100)

  const load = async () => {
    setLoading(true)
    try {
      const res = await auditAPI.logs({ limit })
      setLogs(res.data.logs || [])
    } catch (e) {
      setLogs([])
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [limit])

  const filtered = logs.filter((l) =>
    !filter || JSON.stringify(l).toLowerCase().includes(filter.toLowerCase())
  )

  return (
    <div className="animate-fade-in space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">Audit Logs</h1>
          <p className="section-sub">Complete system activity log</p>
        </div>
        <div className="flex items-center gap-2">
          <select className="input-field text-sm py-2 w-32" value={limit} onChange={(e) => setLimit(parseInt(e.target.value))}>
            {[50, 100, 200, 500].map((n) => <option key={n} value={n}>{n} rows</option>)}
          </select>
          <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
        <input className="input-field pl-10 text-sm" placeholder="Filter logs by action, user, role…"
          value={filter} onChange={(e) => setFilter(e.target.value)} />
      </div>

      <div className="glass-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ScrollText className="w-4 h-4 text-slate-500" />
            <span className="text-sm font-medium text-slate-300">{filtered.length} entries</span>
          </div>
        </div>

        {loading ? (
          <div className="p-8 text-center text-slate-600">Loading audit logs…</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-800">
                  <th className="table-header text-xs">Timestamp</th>
                  <th className="table-header text-xs">Action</th>
                  <th className="table-header text-xs">User</th>
                  <th className="table-header text-xs">Role</th>
                  <th className="table-header text-xs">Status</th>
                  <th className="table-header text-xs">Details</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((log, i) => (
                  <tr key={i} className="border-b border-slate-800/50 hover:bg-slate-900/30">
                    <td className="table-cell text-slate-500 font-mono whitespace-nowrap">
                      {new Date(log.timestamp).toLocaleString()}
                    </td>
                    <td className={`table-cell font-semibold ${actionColor(log.action)}`}>{log.action}</td>
                    <td className="table-cell text-slate-400">{log.user_email || log.user_id?.slice(0,8) || '—'}</td>
                    <td className="table-cell">
                      {log.role && (
                        <span className={`badge-neutral text-[10px] capitalize`}>{log.role.replace('_', ' ')}</span>
                      )}
                    </td>
                    <td className="table-cell">
                      {log.status === 'success'
                        ? <span className="badge-success text-[10px]">success</span>
                        : <span className="badge-danger text-[10px]">{log.status}</span>}
                    </td>
                    <td className="table-cell text-slate-600 font-mono max-w-48 truncate">
                      {log.details ? JSON.stringify(log.details).slice(0, 60) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && (
              <p className="text-center text-slate-600 py-8">No logs found.</p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
