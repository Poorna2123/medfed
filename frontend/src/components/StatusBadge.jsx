import { CheckCircle, AlertTriangle, XCircle, Clock, Wifi, WifiOff, Loader2 } from 'lucide-react'

const configs = {
  online:    { cls: 'badge-success', icon: Wifi,          label: 'Online' },
  training:  { cls: 'badge-info',    icon: Loader2,        label: 'Training', spin: true },
  completed: { cls: 'badge-success', icon: CheckCircle,   label: 'Completed' },
  offline:   { cls: 'badge-neutral', icon: WifiOff,        label: 'Offline' },
  suspicious:{ cls: 'badge-danger',  icon: AlertTriangle,  label: 'Suspicious' },
  failed:    { cls: 'badge-danger',  icon: XCircle,        label: 'Failed' },
  stopped:   { cls: 'badge-warning', icon: XCircle,        label: 'Stopped' },
  enabled:   { cls: 'badge-success', icon: CheckCircle,    label: 'Enabled' },
  disabled:  { cls: 'badge-neutral', icon: Clock,          label: 'Disabled' },
  normal:    { cls: 'badge-success', icon: CheckCircle,    label: 'Normal' },
  active:    { cls: 'badge-success', icon: CheckCircle,    label: 'Active' },
  preparing: { cls: 'badge-warning', icon: Clock,          label: 'Preparing' },
  running:   { cls: 'badge-info',    icon: Loader2,        label: 'Running', spin: true },
}

export default function StatusBadge({ status, label }) {
  const key = (status || '').toLowerCase()
  const config = configs[key] || { cls: 'badge-neutral', icon: Clock, label: status || 'Unknown' }
  const { cls, icon: Icon, spin } = config
  const displayLabel = label || config.label

  return (
    <span className={cls}>
      <Icon className={`w-3 h-3 ${spin ? 'animate-spin' : ''}`} />
      {displayLabel}
    </span>
  )
}
