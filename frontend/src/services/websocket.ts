export type WsEvent = {
  type: string
  session_id: string
  timestamp: string
  data: Record<string, unknown>
}

type Listener = (event: WsEvent) => void

class WsClient {
  private ws: WebSocket | null = null
  private listeners: Listener[] = []
  private pingInterval: ReturnType<typeof setInterval> | null = null

  connect(sessionId: string): void {
    const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const url = `${protocol}://${window.location.host}/ws/${sessionId}`
    this.ws = new WebSocket(url)

    this.ws.onmessage = (e) => {
      try {
        const event: WsEvent = JSON.parse(e.data)
        this.listeners.forEach((fn) => fn(event))
      } catch {}
    }

    this.ws.onopen = () => {
      this.pingInterval = setInterval(() => {
        this.ws?.send(JSON.stringify({ type: 'ping' }))
      }, 30_000)
    }

    this.ws.onclose = () => {
      if (this.pingInterval) clearInterval(this.pingInterval)
    }
  }

  disconnect(): void {
    if (this.pingInterval) clearInterval(this.pingInterval)
    this.ws?.close()
    this.ws = null
  }

  on(listener: Listener): () => void {
    this.listeners.push(listener)
    return () => {
      this.listeners = this.listeners.filter((l) => l !== listener)
    }
  }
}

export const wsClient = new WsClient()
