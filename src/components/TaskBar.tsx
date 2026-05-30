import { useState, useEffect } from 'react'

function WinIcon() {
  return (
    <svg viewBox="0 0 22 22" className="w-4 h-4" fill="none">
      <path d="M2 3.5L10.2 2.4V10.5H2V3.5Z" fill="#4fc3f7" opacity="0.9" />
      <path d="M11.2 2.25L20 1V10.5H11.2V2.25Z" fill="#4fc3f7" opacity="0.9" />
      <path d="M2 11.5H10.2V19.6L2 18.5V11.5Z" fill="#4fc3f7" opacity="0.9" />
      <path d="M11.2 11.5H20V21L11.2 19.75V11.5Z" fill="#4fc3f7" opacity="0.9" />
    </svg>
  )
}

function WifiIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="none" className="w-3.5 h-3.5">
      <circle cx="10" cy="16" r="1.2" fill="#888" />
      <path d="M6.8 12.8C7.7 11.9 8.8 11.4 10 11.4s2.3.5 3.2 1.4" stroke="#888" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M4 10C5.6 8.4 7.7 7.5 10 7.5s4.4.9 6 2.5" stroke="#888" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M1.5 7.3C3.8 5 6.75 3.8 10 3.8s6.2 1.2 8.5 3.5" stroke="#888" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  )
}

function VolumeIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="none" className="w-3.5 h-3.5">
      <path d="M3.5 7H5.5L10 3.5V16.5L5.5 13H3.5C2.95 13 2.5 12.55 2.5 12V8C2.5 7.45 2.95 7 3.5 7Z" fill="#888" />
      <path d="M13 7C14.1 8.1 14.8 9.5 14.8 10S14.1 11.9 13 13" stroke="#888" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M15 5C17 6.8 18.2 8.3 18.2 10S17 13.2 15 15" stroke="#888" strokeWidth="1.3" strokeLinecap="round" />
    </svg>
  )
}

function BatteryIcon() {
  return (
    <svg viewBox="0 0 22 14" fill="none" className="w-4 h-3.5">
      <rect x="1" y="1.5" width="17" height="11" rx="2" stroke="#888" strokeWidth="1.3" />
      <path d="M19 4.5V9.5" stroke="#888" strokeWidth="1.5" strokeLinecap="round" />
      <rect x="3" y="3.5" width="11" height="7" rx="1" fill="#888" opacity="0.9" />
    </svg>
  )
}

export default function TaskBar() {
  const [time, setTime] = useState('')
  const [date, setDate] = useState('')

  useEffect(() => {
    const update = () => {
      const now = new Date()
      setTime(now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: true }))
      setDate(now.toLocaleDateString('en-US', { month: 'numeric', day: 'numeric', year: 'numeric' }))
    }
    update()
    const id = setInterval(update, 1000)
    return () => clearInterval(id)
  }, [])

  return (
    <div
      className="absolute bottom-0 left-0 right-0 h-10 flex items-center px-1 z-30 select-none"
      style={{
        background: 'rgba(10, 10, 16, 0.97)',
        backdropFilter: 'blur(10px)',
        borderTop: '1px solid #1c1c1c',
      }}
    >
      {/* Start button */}
      <button className="h-8 px-3 flex items-center gap-2 rounded hover:bg-white/[0.06] transition-colors duration-150 group cursor-default">
        <WinIcon />
        <span className="text-[11px] text-[#999] group-hover:text-white transition-colors"
          style={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 400 }}
        >
          Start
        </span>
      </button>

      {/* Divider */}
      <div className="w-px h-5 bg-[#1e1e1e] mx-1" />

      {/* Active app pill */}
      <button
        className="h-7 px-3 flex items-center gap-2 rounded cursor-default"
        style={{ background: 'rgba(0,255,136,0.06)', border: '1px solid rgba(0,255,136,0.12)' }}
      >
        <div className="w-1.5 h-1.5 rounded-full bg-[#00ff88]" style={{ boxShadow: '0 0 6px #00ff88' }} />
        <span className="text-[11px] text-[#bbb]" style={{ fontFamily: '"JetBrains Mono", monospace' }}>
          CIBER
        </span>
      </button>

      <div className="flex-1" />

      {/* System tray */}
      <div className="flex items-center gap-3 px-2 opacity-80">
        <WifiIcon />
        <VolumeIcon />
        <BatteryIcon />
      </div>

      <div className="w-px h-5 bg-[#1e1e1e] mx-1" />

      {/* Clock */}
      <div
        className="h-full px-2.5 flex flex-col items-end justify-center cursor-default rounded hover:bg-white/[0.04] transition-colors"
      >
        <span className="text-[11px] text-[#bbb] leading-none" style={{ fontFamily: '"JetBrains Mono", monospace' }}>
          {time}
        </span>
        <span className="text-[9px] text-[#555] leading-none mt-[3px]" style={{ fontFamily: '"JetBrains Mono", monospace' }}>
          {date}
        </span>
      </div>
    </div>
  )
}
