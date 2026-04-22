'use client'
import { useEffect, useRef, useState } from 'react'

export type AudioUpdate = {
  type: 'audio_update'
  db: number
  wave: number[]
}

export type Violation = {
  type: 'violation'
  timestamp: string
  plate: string
  vehicle_type: string
  db: number
  image_path: string
}

export type WsMessage = AudioUpdate | Violation

export function useWebSocket(url: string) {
  const [audioState, setAudioState] = useState<AudioUpdate>({ type: 'audio_update', db: 0, wave: [] })
  const [violations, setViolations] = useState<Violation[]>([])
  const [latestViolation, setLatestViolation] = useState<Violation | null>(null)
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)

  // Load existing violations from REST on mount
  useEffect(() => {
    const apiBase = url.replace(/^ws/, 'http').replace(/\/ws$/, '')
    fetch(`${apiBase}/violations`)
      .then((r) => r.json())
      .then((data: Violation[]) => setViolations(data.slice(0, 100)))
      .catch(() => {})
  }, [url])

  useEffect(() => {
    let ws: WebSocket
    let retryTimer: ReturnType<typeof setTimeout>

    function connect() {
      ws = new WebSocket(url)
      wsRef.current = ws
      ws.onopen = () => setConnected(true)
      ws.onmessage = (e) => {
        const msg: WsMessage = JSON.parse(e.data)
        if (msg.type === 'audio_update') {
          setAudioState(msg)
        } else if (msg.type === 'violation') {
          setViolations((prev) => [msg, ...prev].slice(0, 100))
          setLatestViolation({ ...msg })
        }
      }
      ws.onclose = () => {
        setConnected(false)
        retryTimer = setTimeout(connect, 3000)
      }
      ws.onerror = () => ws.close()
    }

    connect()
    return () => {
      clearTimeout(retryTimer)
      ws?.close()
    }
  }, [url])

  return { audioState, violations, latestViolation, connected }
}
