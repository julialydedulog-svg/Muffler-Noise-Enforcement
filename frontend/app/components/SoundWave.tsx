'use client'
import { useEffect, useRef } from 'react'

type Props = { wave: number[]; db: number }

export default function SoundWave({ wave, db }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!
    const { width, height } = canvas

    ctx.clearRect(0, 0, width, height)

    // background grid
    ctx.strokeStyle = 'rgba(0,255,65,0.05)'
    ctx.lineWidth = 0.5
    for (let x = 0; x < width; x += 40) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke()
    }
    for (let y = 0; y < height; y += 20) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke()
    }

    const isViolation = db >= 99
    const color = isViolation ? '#ef4444' : '#00ff41'
    const glowColor = isViolation ? '#ef444499' : '#00ff4199'

    ctx.strokeStyle = color
    ctx.lineWidth = 2
    ctx.shadowColor = glowColor
    ctx.shadowBlur = isViolation ? 14 : 8

    const data = wave.length ? wave : Array(64).fill(0)
    const step = width / data.length
    const mid = height / 2

    ctx.beginPath()
    data.forEach((v, i) => {
      const x = i * step
      const y = mid - v * mid * 0.9
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)
    })
    ctx.stroke()

    // second pass for extra glow
    ctx.lineWidth = 1
    ctx.globalAlpha = 0.3
    ctx.beginPath()
    data.forEach((v, i) => {
      const x = i * step
      const y = mid - v * mid * 0.9
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)
    })
    ctx.stroke()
    ctx.globalAlpha = 1
  }, [wave, db])

  return (
    <canvas
      ref={canvasRef}
      width={600}
      height={120}
      className="w-full rounded-lg border border-green-800/40 bg-[#010801]"
    />
  )
}
