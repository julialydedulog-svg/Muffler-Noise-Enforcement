'use client'
import { useEffect, useRef } from 'react'

const MJPEG_SRC = 'http://localhost:8000/mjpeg'

// JPEG markers
const SOI_0 = 0xff
const SOI_1 = 0xd8
const EOI_0 = 0xff
const EOI_1 = 0xd9

export default function LiveStream() {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    let active = true
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!

    async function run() {
      while (active) {
        try {
          const res = await fetch(MJPEG_SRC, { cache: 'no-store' })
          const reader = res.body!.getReader()
          let buf = new Uint8Array(0)

          while (active) {
            const { done, value } = await reader.read()
            if (done || !active) break

            // append chunk
            const merged = new Uint8Array(buf.length + value.length)
            merged.set(buf)
            merged.set(value, buf.length)
            buf = merged

            // extract every complete JPEG from the buffer
            while (true) {
              let soi = -1
              for (let i = 0; i < buf.length - 1; i++) {
                if (buf[i] === SOI_0 && buf[i + 1] === SOI_1) { soi = i; break }
              }
              if (soi === -1) { buf = new Uint8Array(0); break }

              let eoi = -1
              for (let i = soi + 2; i < buf.length - 1; i++) {
                if (buf[i] === EOI_0 && buf[i + 1] === EOI_1) { eoi = i + 1; break }
              }
              if (eoi === -1) {
                buf = buf.slice(soi) // keep partial frame
                break
              }

              const jpeg = buf.slice(soi, eoi + 1)
              buf = buf.slice(eoi + 1)

              const blobUrl = URL.createObjectURL(new Blob([jpeg], { type: 'image/jpeg' }))
              const img = new Image()
              img.onload = () => {
                if (!active) { URL.revokeObjectURL(blobUrl); return }
                if (canvas.width !== img.naturalWidth) canvas.width = img.naturalWidth
                if (canvas.height !== img.naturalHeight) canvas.height = img.naturalHeight
                ctx.drawImage(img, 0, 0)
                URL.revokeObjectURL(blobUrl)
              }
              img.onerror = () => URL.revokeObjectURL(blobUrl)
              img.src = blobUrl
            }
          }
          reader.cancel().catch(() => {})
        } catch {
          if (active) await new Promise((r) => setTimeout(r, 1000))
        }
      }
    }

    run()
    return () => { active = false }
  }, [])

  return (
    <div className="rounded-xl overflow-hidden border border-green-700/50 bg-black aspect-video flex items-center justify-center glow-border scanlines">
      <canvas ref={canvasRef} className="w-full h-full object-contain" />
    </div>
  )
}
