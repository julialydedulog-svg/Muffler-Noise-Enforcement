'use client'
import { useWebSocket } from '@/hooks/useWebSocket'
import SoundWave from './components/SoundWave'
import DbMeter from './components/DbMeter'
import LiveStream from './components/LiveStream'
import ViolatorCard from './components/ViolatorCard'
import ViolatorTable from './components/ViolatorTable'
import ViolationAlert from './components/ViolationAlert'

const WS_URL = 'ws://localhost:8000/ws'

export default function Dashboard() {
  const { audioState, violations, latestViolation, connected } = useWebSocket(WS_URL)

  return (
    <>
    <ViolationAlert violation={latestViolation} />
    <main className="min-h-screen bg-[#020d02] text-green-300 p-6 space-y-6 animate-flicker">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-green-700/40 pb-4">
        <div>
          <h1 className="text-2xl font-bold tracking-widest uppercase glow text-green-400">
            Muffler Noise Enforcement
          </h1>
          <p className="text-xs text-green-600 tracking-widest mt-0.5">
            LTO MC No. 2020-2240 — 99 dB THRESHOLD MONITOR
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-mono border border-green-700/50 rounded px-3 py-1.5 glow-border">
          <span className={`h-2 w-2 rounded-full ${connected ? 'bg-green-400 animate-pulse shadow-[0_0_6px_#00ff41]' : 'bg-red-500'}`} />
          <span className={connected ? 'text-green-400 glow-sm' : 'text-red-400'}>
            {connected ? 'SYSTEM ONLINE' : 'DISCONNECTED'}
          </span>
        </div>
      </div>

      {/* Top grid: stream + meter */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-3">
          <h2 className="text-xs font-semibold text-green-500 uppercase tracking-widest">
            &gt; Live Feed
          </h2>
          <LiveStream />
        </div>

        <div className="space-y-3">
          <h2 className="text-xs font-semibold text-green-500 uppercase tracking-widest">
            &gt; Sound Level
          </h2>
          <DbMeter db={audioState.db} />
          <SoundWave wave={audioState.wave} db={audioState.db} />
        </div>
      </div>

      {/* Recent violations */}
      {violations.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-xs font-semibold text-green-500 uppercase tracking-widest flex items-center gap-2">
            &gt; Recent Violations
            <span className="rounded bg-red-700/80 border border-red-500 px-2 py-0.5 text-xs text-red-200 font-bold shadow-[0_0_8px_#ef444466]">
              {violations.length}
            </span>
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-3">
            {violations.slice(0, 6).map((v, i) => (
              <ViolatorCard key={i} violation={v} />
            ))}
          </div>
        </div>
      )}

      {/* Full log table */}
      <div className="space-y-3">
        <h2 className="text-xs font-semibold text-green-500 uppercase tracking-widest">
          &gt; Violation Log
        </h2>
        <ViolatorTable violations={violations} />
      </div>
    </main>
    </>
  )
}
