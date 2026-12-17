import { useState, useRef, useEffect } from 'react'
import { predictionsAPI } from '../services/api'
import { Brain, Upload, AlertCircle, CheckCircle, ImageIcon, X, Info, RefreshCw } from 'lucide-react'
import { Link } from 'react-router-dom'

function ModelStatusBanner({ type }) {
  const [status, setStatus] = useState(null)

  useEffect(() => {
    predictionsAPI.datasets()
      .then(r => {
        const ds = r.data.datasets?.find(d => d.id === type)
        setStatus(ds?.model_available)
      })
      .catch(() => setStatus(null))
  }, [type])

  if (status === null) return null
  if (status) return (
    <div className="flex items-center gap-2 bg-green-950/30 border border-green-900/40 rounded-xl px-3 py-2 text-xs text-green-300">
      <CheckCircle className="w-3.5 h-3.5" /> Trained model ready for inference
    </div>
  )
  return (
    <div className="flex items-center gap-2 bg-amber-950/30 border border-amber-900/40 rounded-xl px-3 py-2 text-xs text-amber-300">
      <Info className="w-3.5 h-3.5 flex-shrink-0" />
      No trained model found. <Link to="/training" className="underline font-semibold">Run federated training first →</Link>
    </div>
  )
}

export default function Predictions() {
  const [tab, setTab] = useState('tabular')
  return (
    <div className="animate-fade-in space-y-6">
      <div>
        <h1 className="section-title">AI Predictions</h1>
        <p className="section-sub">Run inference using the globally trained federated model</p>
      </div>

      <div className="bg-amber-950/30 border border-amber-900/40 rounded-2xl px-4 py-3">
        <p className="text-xs text-amber-300">
          <strong>Medical Disclaimer:</strong> MedFed provides AI-generated predictions for educational and research
          purposes only. These predictions are <strong>not medical diagnoses</strong> and should not be used for
          clinical decision-making.
        </p>
      </div>

      {/* Tab switcher */}
      <div className="flex gap-2">
        {[
          { id: 'tabular', label: '📊 Diabetes Readmission' },
          { id: 'xray', label: '🫁 Chest X-Ray' },
        ].map(({ id, label }) => (
          <button key={id} onClick={() => setTab(id)}
            className={`px-5 py-2.5 rounded-xl text-sm font-semibold border transition-all ${tab === id ? 'bg-primary-950 border-primary-700 text-primary-300' : 'bg-slate-900 border-slate-700 text-slate-400 hover:border-slate-600'}`}>
            {label}
          </button>
        ))}
      </div>

      {tab === 'tabular' ? <TabularPredictor /> : <XRayPredictor />}
    </div>
  )
}

/* ─── Tabular Predictor ──────────────────────────────────── */
function TabularPredictor() {
  const [form, setForm] = useState({
    age: '[50-60)', gender: 'Female', race: 'Caucasian', time_in_hospital: 5,
    num_lab_procedures: 40, num_procedures: 1, num_medications: 15,
    number_outpatient: 0, number_emergency: 0, number_inpatient: 0,
    number_diagnoses: 7, admission_type_id: 1, discharge_disposition_id: 1,
    admission_source_id: 7, A1Cresult: 'None', max_glu_serum: 'None',
    insulin: 'No', diabetesMed: 'Yes', change: 'No',
  })
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const handlePredict = async () => {
    setError(''); setLoading(true); setResult(null)
    try {
      const res = await predictionsAPI.tabular(form)
      setResult(res.data)
    } catch (e) {
      const detail = e.response?.data?.detail
      if (typeof detail === 'string') {
        setError(detail)
      } else {
        setError('Prediction failed. Make sure you have run a Diabetes federated training session first.')
      }
    } finally { setLoading(false) }
  }

  return (
    <div className="space-y-4">
      <ModelStatusBanner type="diabetes" />
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Input */}
        <div className="glass-card p-5 space-y-4">
          <h2 className="font-semibold text-slate-200">Patient Features</h2>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Age Group</label>
              <select className="input-field text-sm" value={form.age} onChange={e => set('age', e.target.value)}>
                {['[0-10)','[10-20)','[20-30)','[30-40)','[40-50)','[50-60)','[60-70)','[70-80)','[80-90)','[90-100)'].map(a => <option key={a}>{a}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Gender</label>
              <select className="input-field text-sm" value={form.gender} onChange={e => set('gender', e.target.value)}>
                {['Female','Male','Unknown/Invalid'].map(g => <option key={g}>{g}</option>)}
              </select>
            </div>
          </div>

          {[
            { k: 'time_in_hospital', label: 'Time in Hospital (days)', min: 1, max: 14 },
            { k: 'num_lab_procedures', label: 'Lab Procedures', min: 0, max: 100 },
            { k: 'num_medications', label: 'Medications', min: 0, max: 80 },
            { k: 'number_diagnoses', label: 'Number of Diagnoses', min: 1, max: 16 },
            { k: 'number_inpatient', label: 'Prior Inpatient Visits', min: 0, max: 20 },
          ].map(({ k, label, min, max }) => (
            <div key={k}>
              <div className="flex justify-between mb-1">
                <label className="label mb-0 text-xs">{label}</label>
                <span className="text-xs text-primary-400 font-mono">{form[k]}</span>
              </div>
              <input type="range" min={min} max={max} value={form[k]}
                onChange={e => set(k, parseInt(e.target.value))}
                className="w-full accent-primary-500 cursor-pointer" />
            </div>
          ))}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Insulin</label>
              <select className="input-field text-sm" value={form.insulin} onChange={e => set('insulin', e.target.value)}>
                {['No','Steady','Up','Down'].map(v => <option key={v}>{v}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Diabetes Med</label>
              <select className="input-field text-sm" value={form.diabetesMed} onChange={e => set('diabetesMed', e.target.value)}>
                {['Yes','No'].map(v => <option key={v}>{v}</option>)}
              </select>
            </div>
          </div>

          {error && (
            <div className="flex items-start gap-2 bg-rose-950/40 border border-rose-800 text-rose-300 rounded-xl px-3 py-2.5 text-sm">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <div>
                <p>{error}</p>
                <Link to="/training" className="text-primary-400 underline text-xs mt-1 inline-block">Go to FL Training →</Link>
              </div>
            </div>
          )}

          <button onClick={handlePredict} disabled={loading} className="btn-primary w-full justify-center">
            {loading ? <><RefreshCw className="w-4 h-4 animate-spin" />Running Inference…</> : <><Brain className="w-4 h-4" />Predict Readmission Risk</>}
          </button>
        </div>

        {/* Result */}
        <div className="glass-card p-5">
          <h2 className="font-semibold text-slate-200 mb-4">Prediction Result</h2>
          {result ? (
            <div className="space-y-4 animate-slide-up">
              <div className={`rounded-2xl border p-5 ${result.predicted_class === 1 ? 'bg-rose-950/40 border-rose-800/60' : 'bg-green-950/40 border-green-800/60'}`}>
                <div className="flex items-center gap-3 mb-3">
                  {result.predicted_class === 1
                    ? <AlertCircle className="w-8 h-8 text-rose-400" />
                    : <CheckCircle className="w-8 h-8 text-green-400" />}
                  <div>
                    <p className="text-2xl font-black text-slate-100">{result.prediction}</p>
                    <p className="text-sm text-slate-400">Confidence: {(result.confidence * 100).toFixed(1)}%</p>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                {[
                  { label: 'Readmission Prob.', value: result.probability_readmitted, barColor: 'bg-rose-500' },
                  { label: 'Not Readmitted', value: result.probability_not_readmitted, barColor: 'bg-green-500' },
                ].map(({ label, value, barColor }) => (
                  <div key={label} className="bg-slate-900/60 border border-slate-800 rounded-xl p-3">
                    <p className="text-xs text-slate-500 mb-1">{label}</p>
                    <p className="text-xl font-bold text-slate-100">{(value * 100).toFixed(1)}%</p>
                    <div className="mt-2 h-1.5 bg-slate-800 rounded-full overflow-hidden">
                      <div className={`h-full rounded-full ${barColor}`} style={{ width: `${value * 100}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              <div className="bg-slate-900/50 rounded-xl p-2.5 border border-slate-800">
                <p className="text-[10px] text-slate-500 font-mono">Model: {result.model_version}</p>
              </div>

              <p className="text-[11px] text-amber-500/80 bg-amber-950/30 border border-amber-900/40 rounded-xl px-3 py-2 leading-relaxed">
                ⚠ {result.disclaimer}
              </p>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-slate-600">
              <Brain className="w-12 h-12 mb-3 opacity-30" />
              <p className="text-sm">Prediction will appear here</p>
              <p className="text-xs text-slate-700 mt-1">Run training first, then click Predict</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

/* ─── X-Ray Predictor ────────────────────────────────────── */
function XRayPredictor() {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const inputRef = useRef()

  const handleFile = (f) => {
    if (!f) return
    if (!['image/jpeg','image/jpg','image/png'].includes(f.type)) {
      setError('Please upload a JPEG or PNG image.')
      return
    }
    setFile(f); setResult(null); setError('')
    const reader = new FileReader()
    reader.onload = e => setPreview(e.target.result)
    reader.readAsDataURL(f)
  }

  const handleDrop = e => { e.preventDefault(); handleFile(e.dataTransfer.files[0]) }

  const handlePredict = async () => {
    if (!file) return
    setError(''); setLoading(true); setResult(null)
    try {
      const res = await predictionsAPI.xray(file)
      setResult(res.data)
    } catch (e) {
      const detail = e.response?.data?.detail
      if (typeof detail === 'string') {
        setError(detail)
      } else {
        setError('X-Ray prediction failed. Run a Chest X-Ray federated training session first.')
      }
    } finally { setLoading(false) }
  }

  const clearFile = e => { e.stopPropagation(); setFile(null); setPreview(null); setResult(null); setError('') }

  return (
    <div className="space-y-4">
      <ModelStatusBanner type="chest_xray" />
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        {/* Upload */}
        <div className="glass-card p-5 space-y-4">
          <h2 className="font-semibold text-slate-200">Upload Chest X-Ray</h2>

          <div onDrop={handleDrop} onDragOver={e => e.preventDefault()} onClick={() => inputRef.current?.click()}
            className="border-2 border-dashed border-slate-700 hover:border-primary-600 rounded-2xl p-8 text-center cursor-pointer transition-all group">
            {preview ? (
              <div className="relative inline-block">
                <img src={preview} alt="X-ray preview" className="max-h-48 mx-auto rounded-xl object-contain" />
                <button className="absolute -top-2 -right-2 bg-slate-900 border border-slate-700 rounded-full p-1 text-slate-400 hover:text-rose-400" onClick={clearFile}>
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>
            ) : (
              <>
                <ImageIcon className="w-10 h-10 text-slate-600 mx-auto mb-3 group-hover:text-primary-500 transition-colors" />
                <p className="text-slate-400 font-medium">Drop X-ray image here</p>
                <p className="text-xs text-slate-600 mt-1">PNG or JPEG — drag & drop or click</p>
              </>
            )}
            <input ref={inputRef} type="file" accept=".png,.jpg,.jpeg" className="hidden"
              onChange={e => handleFile(e.target.files[0])} />
          </div>

          {file && (
            <div className="flex items-center gap-2 text-xs text-slate-500 font-mono bg-slate-900/50 rounded-xl px-3 py-2 border border-slate-800">
              <Upload className="w-3 h-3" />{file.name} ({(file.size/1024).toFixed(1)} KB)
            </div>
          )}

          {error && (
            <div className="flex items-start gap-2 bg-rose-950/40 border border-rose-800 text-rose-300 rounded-xl px-3 py-2.5 text-sm">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <div>
                <p>{error}</p>
                <Link to="/training" className="text-primary-400 underline text-xs mt-1 inline-block">Go to FL Training →</Link>
              </div>
            </div>
          )}

          <button onClick={handlePredict} disabled={!file || loading} className="btn-primary w-full justify-center">
            {loading ? <><RefreshCw className="w-4 h-4 animate-spin" />Analyzing…</> : <><Brain className="w-4 h-4" />Classify X-Ray</>}
          </button>
        </div>

        {/* Result */}
        <div className="glass-card p-5">
          <h2 className="font-semibold text-slate-200 mb-4">Classification Result</h2>
          {result ? (
            <div className="space-y-4 animate-slide-up">
              <div className={`rounded-2xl border p-5 ${result.predicted_class === 1 ? 'bg-rose-950/40 border-rose-800/60' : 'bg-green-950/40 border-green-800/60'}`}>
                <p className={`text-3xl font-black mb-1 ${result.predicted_class === 1 ? 'text-rose-300' : 'text-green-300'}`}>{result.prediction}</p>
                <p className="text-sm text-slate-400">Confidence: {(result.confidence * 100).toFixed(1)}%</p>
              </div>

              <div className="space-y-3">
                {[
                  { label: 'NORMAL', value: result.probability_normal, color: 'bg-green-500' },
                  { label: 'PNEUMONIA', value: result.probability_pneumonia, color: 'bg-rose-500' },
                ].map(({ label, value, color }) => (
                  <div key={label}>
                    <div className="flex justify-between text-xs text-slate-400 mb-1.5">
                      <span className="font-semibold">{label}</span>
                      <span>{(value * 100).toFixed(1)}%</span>
                    </div>
                    <div className="h-3 bg-slate-800 rounded-full overflow-hidden">
                      <div className={`h-full rounded-full transition-all duration-700 ${color}`} style={{ width: `${value * 100}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              <p className="text-[11px] text-amber-500/80 bg-amber-950/30 border border-amber-900/40 rounded-xl px-3 py-2 leading-relaxed">
                ⚠ {result.disclaimer}
              </p>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-slate-600">
              <ImageIcon className="w-12 h-12 mb-3 opacity-30" />
              <p className="text-sm">Upload an X-ray to get classification</p>
              <p className="text-xs text-slate-700 mt-1">Requires a trained image federated model</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
