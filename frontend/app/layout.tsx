import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Muffler Noise Enforcement — LTO MC 2020-2240',
  description: 'Real-time muffler noise and license plate violation monitoring system',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
