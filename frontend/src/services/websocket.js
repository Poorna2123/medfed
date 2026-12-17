// WebSocket: use current host so it works regardless of backend port
const WS_BASE = import.meta.env.VITE_WS_URL || `ws://${window.location.hostname}:${window.location.port}`

export function createTrainingSocket(sessionId, { onMessage, onOpen, onClose, onError } = {}) {
  const ws = new WebSocket(`${WS_BASE}/api/training/ws/${sessionId}`)

  ws.onopen = () => {
    console.log('[WS] Training socket connected:', sessionId)
    onOpen?.()
  }

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      onMessage?.(data)
    } catch (e) {
      console.warn('[WS] Parse error:', e)
    }
  }

  ws.onclose = () => {
    console.log('[WS] Training socket closed')
    onClose?.()
  }

  ws.onerror = (err) => {
    console.error('[WS] Error:', err)
    onError?.(err)
  }

  return {
    close: () => ws.close(),
    send: (data) => ws.send(JSON.stringify(data)),
    get readyState() { return ws.readyState },
  }
}
