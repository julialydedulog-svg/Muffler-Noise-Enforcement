'use client'
import { useEffect, useState } from 'react'
import type { Violation } from '@/hooks/useWebSocket'

type Props = { violation: Violation | null }

const VEHICLE_ICON: Record<string, string> = {
  Car: '🚗',
  Motorcycle: '🏍️',
  Bus: '🚌',
  Truck: '🚛',
  Unknown: '🚘',
}

export default function ViolationAlert({ violation }: Props) {
  const [visible, setVisible] = useState(false)
  const [current, setCurrent] = useState<Violation | null>(null)
  const [countdown, setCountdown] = useState(5)

  useEffect(() => {
    if (!violation) return
    setCurrent(violation)
    setVisible(true)
    setCountdown(5)
  }, [violation])

  useEffect(() => {
    if (!visible) return
    if (countdown <= 0) { setVisible(false); return }
    const t = setTimeout(() => setCountdown((c) => c - 1), 1000)
    return () => clearTimeout(t)
  }, [visible, countdown])

  if (!visible || !current) return null

  const imgSrc = `http://localhost:8000/snapshots/${current.image_path.split(/[\\/]/).pop()}`
  const icon = VEHICLE_ICON[current.vehicle_type] ?? '🚘'

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm animate-in fade-in duration-200">
      {/* red screen-edge flash */}
      <div className="pointer-events-none fixed inset-0 border-4 border-red-500 shadow-[inset_0_0_60px_#ef444466] animate-pulse rounded-none" />

      <div className="relative w-full max-w-lg mx-4 rounded-2xl border-2 border-red-500 bg-[#0d0101] shadow-[0_0_40px_#ef444488] overflow-hidden">
        {/* top bar */}
        <div className="flex items-center justify-between bg-red-900/40 border-b border-red-700/60 px-4 py-2">
          <span className="text-xs font-mono font-bold text-red-400 tracking-widest animate-pulse uppercase">
            !! VIOLATION DETECTED !!
          </span>
          <div className="flex items-center gap-3">
            <span className="text-xs font-mono text-red-500">
              AUTO-CLOSE {countdown}s
            </span>
            <button
              onClick={() => setVisible(false)}
              className="text-red-400 hover:text-white font-mono text-lg leading-none"
            >
              ×
            </button>
          </div>
        </div>

        {/* snapshot */}
        <div className="relative bg-black">
          <img
            src={imgSrc}
            alt="violation snapshot"
            className="w-full max-h-72 object-contain"
            onError={(e) => {
              (e.target as HTMLImageElement).src = ''
              ;(e.target as HTMLImageElement).alt = 'No snapshot'
            }}
          />
          {/* plate overlay on image */}
          <div className="absolute bottom-2 left-1/2 -translate-x-1/2 bg-black/70 border border-green-500/60 rounded px-4 py-1">
            <span className="text-2xl font-mono font-bold text-green-300 tracking-[0.3em] glow">
              {current.plate || 'UNDETECTED'}
            </span>
          </div>
        </div>

        {/* details */}
        <div className="grid grid-cols-3 divide-x divide-green-900/40 border-t border-green-900/40">
          <div className="flex flex-col items-center py-3 gap-0.5">
            <span className="text-xs text-green-700 uppercase tracking-widest">Vehicle</span>
            <span className="text-sm font-mono text-green-400 font-bold">
              {icon} {current.vehicle_type}
            </span>
          </div>
          <div className="flex flex-col items-center py-3 gap-0.5">
            <span className="text-xs text-green-700 uppercase tracking-widest">dB Level</span>
            <span className="text-xl font-mono font-bold text-red-400">
              {current.db.toFixed(1)} dB
            </span>
          </div>
          <div className="flex flex-col items-center py-3 gap-0.5">
            <span className="text-xs text-green-700 uppercase tracking-widest">Time</span>
            <span className="text-xs font-mono text-green-500">
              {current.timestamp.replace('T', ' ')}
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}
