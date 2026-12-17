import { Link } from 'react-router-dom'
import { Activity, Shield, RefreshCw, Lock, Brain, AlertTriangle, BarChart3, ArrowRight, ChevronRight } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export default function Home() {
  const { isAuthenticated } = useAuth()

  const features = [
    { icon: Lock, title: 'Differential Privacy', desc: 'Gaussian noise injected into model updates to protect individual data points from reconstruction.', color: 'text-primary-400', bg: 'bg-primary-950/50 border-primary-900/40' },
    { icon: RefreshCw, title: 'Federated Learning', desc: 'Local models train on private hospital data. Only protected updates leave each institution.', color: 'text-indigo-400', bg: 'bg-indigo-950/50 border-indigo-900/40' },
    { icon: Shield, title: 'Secure Aggregation', desc: 'Simulated SecAgg protocol ensures the server aggregates updates without seeing raw client parameters.', color: 'text-cyan-400', bg: 'bg-cyan-950/50 border-cyan-900/40' },
    { icon: Brain, title: 'AI Prediction', desc: 'Global federated model delivers readmission risk and pneumonia classification with zero raw data sharing.', color: 'text-violet-400', bg: 'bg-violet-950/50 border-violet-900/40' },
    { icon: AlertTriangle, title: 'Anomaly Detection', desc: 'Z-score and statistical methods flag suspicious client updates that may indicate model poisoning.', color: 'text-amber-400', bg: 'bg-amber-950/50 border-amber-900/40' },
    { icon: BarChart3, title: 'Training Analytics', desc: 'Full round-by-round performance tracking: accuracy, loss, F1, communication overhead, and privacy budget.', color: 'text-medical-400', bg: 'bg-medical-950/50 border-medical-900/40' },
  ]

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Hero */}
      <section className="relative min-h-screen flex items-center justify-center overflow-hidden pt-16">
        {/* Background blobs */}
        <div className="absolute inset-0">
          <div className="absolute top-20 left-1/4 w-[600px] h-[600px] bg-primary-900/20 rounded-full blur-[120px]" />
          <div className="absolute bottom-20 right-1/4 w-[400px] h-[400px] bg-indigo-900/20 rounded-full blur-[100px]" />
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[400px] bg-gradient-to-r from-transparent via-primary-950/30 to-transparent" />
        </div>

        {/* Grid overlay */}
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PGRlZnM+PHBhdHRlcm4gaWQ9ImdyaWQiIHdpZHRoPSI2MCIgaGVpZ2h0PSI2MCIgcGF0dGVyblVuaXRzPSJ1c2VyU3BhY2VPblVzZSI+PHBhdGggZD0iTSAxMCAwIEwgMCA0MCBNIDB6IiBmaWxsPSJub25lIiBzdHJva2U9InJnYmEoMjU1LDI1NSwyNTUsMC4wMikiIHN0cm9rZS13aWR0aD0iMSIvPjwvcGF0dGVybj48L2RlZnM+PHJlY3Qgd2lkdGg9IjEwMCUiIGhlaWdodD0iMTAwJSIgZmlsbD0idXJsKCNncmlkKSIvPjwvc3ZnPg==')] opacity-40" />

        <div className="relative max-w-5xl mx-auto px-4 text-center animate-fade-in">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 bg-primary-950/60 border border-primary-800/60 rounded-full px-4 py-1.5 mb-8">
            <span className="w-1.5 h-1.5 rounded-full bg-medical-400 animate-pulse" />
            <span className="text-xs font-semibold text-primary-300">Simulated Federated Healthcare Environment</span>
          </div>

          {/* Logo mark */}
          <div className="flex items-center justify-center gap-4 mb-6">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary-500 to-indigo-600 flex items-center justify-center shadow-2xl shadow-primary-500/30">
              <Activity className="w-8 h-8 text-white" />
            </div>
          </div>

          <h1 className="text-6xl lg:text-8xl font-black mb-4">
            <span className="text-gradient">MedFed</span>
          </h1>
          <p className="text-xl lg:text-2xl font-bold text-slate-200 mb-3">
            Secure Healthcare AI<br />Without Sharing Patient Data
          </p>
          <p className="text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed">
            MedFed demonstrates privacy-preserving federated learning across simulated healthcare institutions.
            Local models learn from local datasets while protected model updates are collaboratively aggregated
            into a global model.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-4 mb-16">
            <Link to={isAuthenticated ? '/dashboard' : '/login'} className="btn-primary text-base px-7 py-3">
              Launch Dashboard <ArrowRight className="w-4 h-4" />
            </Link>
            <Link to="/about" className="btn-secondary text-base px-7 py-3">
              Explore Federated Learning
            </Link>
          </div>

          {/* Architecture diagram */}
          <div className="max-w-2xl mx-auto glass-card p-6">
            <p className="text-xs text-slate-500 uppercase tracking-widest mb-5 font-semibold">Federated Architecture</p>
            <div className="flex items-center justify-center gap-3 flex-wrap">
              {['Hospital Alpha', 'Hospital Beta', 'Hospital Gamma'].map((h) => (
                <div key={h} className="bg-slate-900 border border-primary-900/40 rounded-xl px-3 py-2 text-xs text-primary-300 font-semibold">
                  {h}
                </div>
              ))}
              <div className="text-slate-500">→</div>
              <div className="bg-primary-950 border border-primary-800/60 rounded-xl px-4 py-2 text-xs text-primary-200 font-bold">
                🔐 Secure Aggregation
              </div>
              <div className="text-slate-500">→</div>
              <div className="bg-medical-950/60 border border-medical-800/40 rounded-xl px-3 py-2 text-xs text-medical-300 font-bold">
                Global AI Model
              </div>
            </div>
            <div className="mt-4 bg-slate-900/60 rounded-lg px-4 py-2">
              <p className="text-[11px] text-slate-500 text-center">
                Raw Patient Data <span className="text-rose-400 font-bold">NEVER</span> leaves the simulated hospital environment
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24 px-4 max-w-6xl mx-auto">
        <div className="text-center mb-14">
          <h2 className="text-3xl font-extrabold text-slate-100 mb-3">Core Capabilities</h2>
          <p className="text-slate-400">Academic research platform with production-grade concepts</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {features.map(({ icon: Icon, title, desc, color, bg }) => (
            <div key={title} className={`rounded-2xl border p-5 transition-all duration-200 hover:scale-[1.02] hover:shadow-card-hover ${bg} bg-opacity-40`}>
              <div className={`w-10 h-10 rounded-xl bg-slate-900/80 border border-slate-800 flex items-center justify-center mb-4 ${color}`}>
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-slate-100 mb-2">{title}</h3>
              <p className="text-sm text-slate-400 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Privacy Flow */}
      <section className="py-16 px-4 max-w-4xl mx-auto">
        <div className="glass-card p-8">
          <h2 className="text-2xl font-bold text-slate-100 mb-2 text-center">Privacy Architecture</h2>
          <p className="text-slate-400 text-sm text-center mb-8">How patient data stays private throughout the federated process</p>
          <div className="flex flex-col items-center gap-2">
            {[
              { step: 'Local Data', note: 'Stays at hospital', color: 'bg-slate-800 border-slate-700' },
              { step: 'Local Training', note: 'Model trains on private data', color: 'bg-slate-800 border-slate-700' },
              { step: 'DP Protection', note: 'Gaussian noise applied', color: 'bg-primary-950 border-primary-900/60' },
              { step: 'Secure Aggregation', note: 'Masked updates aggregated', color: 'bg-primary-950 border-primary-900/60' },
              { step: 'Global Model', note: 'Shared model improvement', color: 'bg-medical-950 border-medical-900/60' },
            ].map(({ step, note, color }, i) => (
              <div key={step} className="flex flex-col items-center">
                <div className={`rounded-xl border px-6 py-2.5 text-sm font-semibold text-slate-200 ${color}`}>
                  {step} <span className="text-slate-500 font-normal text-xs ml-2">{note}</span>
                </div>
                {i < 4 && <div className="w-0.5 h-5 bg-slate-700" />}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Disclaimer */}
      <section className="py-12 px-4 text-center border-t border-slate-800/60">
        <p className="text-xs text-slate-600 max-w-2xl mx-auto">
          MedFed is an academic prototype using public datasets and simulated healthcare clients.
          It is not connected to real hospitals and does not provide medical diagnosis.
          For Educational and Research Purposes Only.
        </p>
      </section>
    </div>
  )
}
