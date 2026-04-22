'use client'

type Props = { db: number }

const THRESHOLD = 99
const MAX_DB = 120

export default function DbMeter({ db }: Props) {
  const pct = Math.min(100, Math.max(0, (db / MAX_DB) * 100))
  const isViolation = db >= THRESHOLD
  const barColor = isViolation
    ? 'bg-red-500 shadow-[0_0_10px_#ef4444]'
    : db >= 85
    ? 'bg-yellow-400 shadow-[0_0_8px_#facc15]'
    : 'bg-green-400 shadow-[0_0_8px_#00ff41]'

  return (
    <div className="rounded-xl bg-[#020d02] border border-green-700/40 p-4 space-y-2 glow-border">
      <div className="flex items-end justify-between">
        <span className="text-xs text-green-600 uppercase tracking-widest">Sound Level</span>
        <span className={`text-3xl font-mono font-bold tracking-wider ${isViolation ? 'text-red-400 animate-pulse shadow-none' : 'text-green-400 glow'}`}>
          {db.toFixed(1)} <span className="text-lg">dB</span>
        </span>
      </div>

      <div className="relative h-4 w-full rounded-full bg-green-950/60 border border-green-800/40 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-100 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
        {/* threshold marker */}
        <div
          className="absolute top-0 h-full w-0.5 bg-white/50"
          style={{ left: `${(THRESHOLD / MAX_DB) * 100}%` }}
        />
      </div>

      <div className="flex justify-between text-xs text-green-700 font-mono">
        <span>0 dB</span>
        <span className="text-yellow-500">99 dB LIMIT</span>
        <span>{MAX_DB} dB</span>
      </div>

      {isViolation && (
        <div className="rounded border border-red-500 bg-red-900/30 px-3 py-2 text-sm font-bold text-red-400 text-center tracking-widest animate-pulse shadow-[0_0_12px_#ef444466]">
          !! VIOLATION — THRESHOLD EXCEEDED !!
        </div>
      )}
    </div>
  )
}
