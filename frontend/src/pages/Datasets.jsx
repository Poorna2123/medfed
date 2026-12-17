import { useEffect, useState } from 'react'
import { datasetsAPI } from '../services/api'
import { Database, CheckCircle, XCircle, ExternalLink, RefreshCw } from 'lucide-react'

export default function Datasets() {
  const [datasets, setDatasets] = useState([])
  const [note, setNote] = useState('')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      const res = await datasetsAPI.list()
      setDatasets(res.data.datasets || [])
      setNote(res.data.disclaimer || '')
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="section-title">Datasets</h1>
          <p className="section-sub">Federated learning dataset information and availability</p>
        </div>
        <button onClick={load} disabled={loading} className="btn-secondary text-sm py-2 px-3">
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {note && (
        <div className="bg-primary-950/30 border border-primary-900/40 rounded-2xl px-4 py-3">
          <p className="text-xs text-primary-300 font-medium">⚠ {note}</p>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {loading ? (
          [1,2].map(i => <div key={i} className="skeleton h-64 rounded-2xl" />)
        ) : (
          datasets.map((ds) => <DatasetCard key={ds.id} dataset={ds} />)
        )}
      </div>

      <div className="glass-card p-5">
        <h2 className="font-semibold text-slate-200 mb-3">Dataset Placement Instructions</h2>
        <div className="space-y-3 font-mono text-sm">
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
            <p className="text-medical-400 font-semibold mb-2"># Diabetes Dataset</p>
            <p className="text-slate-400">Download from <a href="https://www.kaggle.com/datasets/brandao/diabetes" target="_blank" rel="noreferrer" className="text-primary-400 underline">Kaggle</a></p>
            <p className="text-slate-500 mt-1">Place at: <span className="text-amber-400">data/diabetes/diabetic_data.csv</span></p>
          </div>
          <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-4">
            <p className="text-medical-400 font-semibold mb-2"># Chest X-Ray Dataset</p>
            <p className="text-slate-400">Download from <a href="https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia" target="_blank" rel="noreferrer" className="text-primary-400 underline">Kaggle</a></p>
            <p className="text-slate-500 mt-1">Place at: <span className="text-amber-400">data/chest_xray/train/NORMAL/*.jpeg</span></p>
            <p className="text-slate-500 mt-0.5">          <span className="text-amber-400">data/chest_xray/train/PNEUMONIA/*.jpeg</span></p>
          </div>
        </div>
      </div>
    </div>
  )
}

function DatasetCard({ dataset }) {
  const { id, name, type, task, experiment, kaggle, info } = dataset
  const available = info?.available

  return (
    <div className="glass-card p-5">
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-600 to-indigo-700 flex items-center justify-center">
            <Database className="w-5 h-5 text-white" />
          </div>
          <div>
            <h3 className="font-bold text-slate-100">{name}</h3>
            <p className="text-xs text-slate-500">{type}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {available
            ? <span className="badge-success"><CheckCircle className="w-3 h-3" />Available</span>
            : <span className="badge-danger"><XCircle className="w-3 h-3" />Missing</span>}
        </div>
      </div>

      <div className="space-y-2 mb-4">
        <Row label="Task" value={task} />
        <Row label="Experiment" value={experiment} />
        {available && id === 'diabetes' && (
          <>
            <Row label="Records" value={info.num_records?.toLocaleString()} />
            <Row label="Features" value={info.num_features} />
          </>
        )}
        {available && id === 'chest_xray' && info.splits && (
          <>
            <Row label="Train Normal" value={info.splits.train?.NORMAL} />
            <Row label="Train Pneumonia" value={info.splits.train?.PNEUMONIA} />
            <Row label="Total Images" value={info.total_images?.toLocaleString()} />
          </>
        )}
        {!available && (
          <div className="bg-amber-950/30 border border-amber-900/40 rounded-xl p-3">
            <p className="text-xs text-amber-400">Dataset not found at expected path.</p>
            <p className="text-xs text-slate-500 mt-1 font-mono">{info?.path}</p>
          </div>
        )}
      </div>

      <div className="flex items-center justify-between pt-3 border-t border-slate-800">
        <p className="text-[10px] text-slate-600">Public Kaggle dataset</p>
        {kaggle && (
          <a href={kaggle} target="_blank" rel="noreferrer"
            className="flex items-center gap-1 text-xs text-primary-400 hover:text-primary-300">
            Kaggle <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    </div>
  )
}

function Row({ label, value }) {
  return (
    <div className="flex justify-between text-xs">
      <span className="text-slate-500">{label}</span>
      <span className="text-slate-300 font-medium">{value ?? '—'}</span>
    </div>
  )
}
