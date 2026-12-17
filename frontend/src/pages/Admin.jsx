import { useEffect, useState } from 'react'
import { adminAPI } from '../services/api'
import StatusBadge from '../components/StatusBadge'
import { Settings, Users, Trash2, RefreshCw, AlertCircle } from 'lucide-react'

export default function Admin() {
  const [overview, setOverview] = useState(null)
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [deleteConfirm, setDeleteConfirm] = useState(null)

  const load = async () => {
    setLoading(true)
    try {
      const [ovRes, usRes] = await Promise.allSettled([adminAPI.overview(), adminAPI.users()])
      if (ovRes.status === 'fulfilled') setOverview(ovRes.value.data)
      if (usRes.status === 'fulfilled') setUsers(usRes.value.data.users || [])
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleDelete = async (userId) => {
    try {
      await adminAPI.deleteUser(userId)
      setUsers((u) => u.filter((x) => x.user_id !== userId))
      setDeleteConfirm(null)
    } catch (e) { alert(e.response?.data?.detail || 'Delete failed') }
  }

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">Admin Panel</h1>
          <p className="section-sub">System management and user administration</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Overview cards */}
      {overview && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Users', value: overview.total_users },
            { label: 'Sessions', value: overview.total_sessions },
            { label: 'Hospitals', value: overview.hospitals?.length },
            { label: 'Datasets', value: [overview.diabetes_dataset?.available, overview.xray_dataset?.available].filter(Boolean).length + '/2' },
          ].map(({ label, value }) => (
            <div key={label} className="glass-card p-4 text-center">
              <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">{label}</p>
              <p className="text-3xl font-black text-slate-100">{value}</p>
            </div>
          ))}
        </div>
      )}

      {/* Sessions */}
      {overview?.sessions_summary?.length > 0 && (
        <div className="glass-card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-800">
            <h2 className="font-semibold text-slate-200">Training Sessions</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-slate-800">
                  <th className="table-header">Session ID</th>
                  <th className="table-header">Status</th>
                  <th className="table-header">Dataset</th>
                  <th className="table-header">Strategy</th>
                  <th className="table-header">Rounds</th>
                </tr>
              </thead>
              <tbody>
                {overview.sessions_summary.map((s) => (
                  <tr key={s.session_id} className="border-b border-slate-800/50">
                    <td className="table-cell font-mono text-xs text-slate-500">{s.session_id?.slice(0,12)}…</td>
                    <td className="table-cell"><StatusBadge status={s.status} /></td>
                    <td className="table-cell capitalize">{s.dataset}</td>
                    <td className="table-cell uppercase">{s.strategy}</td>
                    <td className="table-cell">{s.rounds}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Users */}
      <div className="glass-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center gap-2">
          <Users className="w-4 h-4 text-slate-500" />
          <h2 className="font-semibold text-slate-200">User Management</h2>
        </div>
        {loading ? (
          <div className="p-6 text-center text-slate-600">Loading…</div>
        ) : (
          <table className="w-full">
            <thead>
              <tr className="border-b border-slate-800">
                <th className="table-header">Name</th>
                <th className="table-header">Email</th>
                <th className="table-header">Role</th>
                <th className="table-header">Created</th>
                <th className="table-header">Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.user_id} className="border-b border-slate-800/50 hover:bg-slate-900/30">
                  <td className="table-cell font-semibold text-slate-200">{u.full_name}</td>
                  <td className="table-cell text-slate-400">{u.email}</td>
                  <td className="table-cell capitalize">
                    <span className={`badge-${u.role === 'admin' ? 'danger' : u.role === 'researcher' ? 'info' : 'neutral'} text-xs`}>
                      {u.role?.replace('_', ' ')}
                    </span>
                  </td>
                  <td className="table-cell text-slate-500 text-xs">
                    {u.created_at ? new Date(u.created_at).toLocaleDateString() : '—'}
                  </td>
                  <td className="table-cell">
                    {deleteConfirm === u.user_id ? (
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-rose-400">Confirm?</span>
                        <button onClick={() => handleDelete(u.user_id)} className="text-rose-400 hover:text-rose-300 text-xs font-semibold">Yes</button>
                        <button onClick={() => setDeleteConfirm(null)} className="text-slate-500 text-xs">No</button>
                      </div>
                    ) : (
                      <button onClick={() => setDeleteConfirm(u.user_id)}
                        className="p-1.5 rounded-lg text-slate-600 hover:text-rose-400 hover:bg-rose-950/30 transition-all">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
