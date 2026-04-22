'use client'
import type { Violation } from '@/hooks/useWebSocket'

type Props = { violations: Violation[] }

export default function ViolatorTable({ violations }: Props) {
  if (!violations.length) {
    return (
      <p className="text-center text-green-700 py-6 text-sm font-mono tracking-widest">
        [ NO VIOLATIONS RECORDED ]
      </p>
    )
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-green-700/40 glow-border">
      <table className="w-full text-sm font-mono">
        <thead className="bg-green-950/60 text-green-500 text-left border-b border-green-700/40">
          <tr>
            <th className="px-4 py-3 uppercase tracking-widest text-xs">Timestamp</th>
            <th className="px-4 py-3 uppercase tracking-widest text-xs">Vehicle</th>
            <th className="px-4 py-3 uppercase tracking-widest text-xs">Plate</th>
            <th className="px-4 py-3 uppercase tracking-widest text-xs">dB Level</th>
            <th className="px-4 py-3 uppercase tracking-widest text-xs">Snapshot</th>
          </tr>
        </thead>
        <tbody>
          {violations.map((v, i) => {
            const imgSrc = `http://localhost:8000/snapshots/${v.image_path.split(/[\\/]/).pop()}`
            return (
              <tr
                key={i}
                className="border-t border-green-900/40 hover:bg-green-950/30 transition-colors"
              >
                <td className="px-4 py-3 text-green-600 whitespace-nowrap">{v.timestamp}</td>
                <td className="px-4 py-3 text-green-400 font-bold">{v.vehicle_type}</td>
                <td className="px-4 py-3 font-bold text-green-300 tracking-widest glow-sm">
                  {v.plate || 'UNKNOWN'}
                </td>
                <td className="px-4 py-3 text-red-400 font-bold">{v.db.toFixed(1)} dB</td>
                <td className="px-4 py-3">
                  <a href={imgSrc} target="_blank" rel="noopener noreferrer">
                    <img
                      src={imgSrc}
                      alt="snapshot"
                      className="h-10 w-16 rounded object-cover bg-[#010801] border border-green-800/30 hover:border-green-500 transition-colors"
                      onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }}
                    />
                  </a>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
