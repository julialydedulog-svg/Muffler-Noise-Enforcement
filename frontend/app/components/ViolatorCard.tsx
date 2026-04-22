'use client'
import type { Violation } from '@/hooks/useWebSocket'

type Props = { violation: Violation }

const VEHICLE_ICON: Record<string, string> = {
  Car: '🚗',
  Motorcycle: '🏍️',
  Bus: '🚌',
  Truck: '🚛',
  Unknown: '🚘',
}

export default function ViolatorCard({ violation }: Props) {
  const imgSrc = `http://localhost:8000/snapshots/${violation.image_path.split(/[\\/]/).pop()}`
  const icon = VEHICLE_ICON[violation.vehicle_type] ?? '🚘'

  return (
    <div className="flex gap-3 rounded-xl border border-red-600/60 bg-[#0d0101] p-3 animate-in fade-in slide-in-from-top-2 duration-300 shadow-[0_0_12px_#ef444430]">
      <img
        src={imgSrc}
        alt="violation snapshot"
        className="h-20 w-28 rounded-lg object-cover bg-[#010801] flex-shrink-0 border border-green-800/30"
        onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }}
      />
      <div className="flex flex-col justify-center gap-1 min-w-0">
        <div className="flex items-center gap-1.5">
          <span className="text-base">{icon}</span>
          <span className="text-xs font-bold text-green-400 uppercase tracking-widest glow-sm">
            {violation.vehicle_type}
          </span>
        </div>
        <p className="text-lg font-mono font-bold text-green-300 tracking-widest truncate glow-sm">
          {violation.plate || 'UNKNOWN'}
        </p>
        <p className="text-red-400 font-bold font-mono text-sm shadow-[0_0_6px_#ef444466]">
          {violation.db.toFixed(1)} dB
        </p>
        <p className="text-xs text-green-700 font-mono">{violation.timestamp}</p>
      </div>
    </div>
  )
}
