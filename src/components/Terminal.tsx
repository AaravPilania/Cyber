import { useState, useEffect, useRef } from 'react'

const COMMANDS = [
  'open spotify and skip to next track',
  'mute Teams before the meeting starts',
  'send my standup update to Slack',
  'compress all screenshots from last week',
]

const TYPING_SPEED = 44
const DELETE_SPEED = 16
const PAUSE_AFTER_TYPE = 2200
const PAUSE_BEFORE_TYPE = 320

export default function Terminal() {
  // Start with first command already typed — "already running" feel
  const [displayText, setDisplayText] = useState(COMMANDS[0])
  const cmdIdxRef = useRef(0)
  const charIdxRef = useRef(COMMANDS[0].length)
  const phaseRef = useRef<'pause' | 'clearing' | 'typing'>('pause')
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    const schedule = (fn: () => void, delay: number) => {
      timerRef.current = setTimeout(fn, delay)
    }

    const tick = () => {
      if (phaseRef.current === 'pause') {
        // Start clearing the current command
        phaseRef.current = 'clearing'
        schedule(tick, DELETE_SPEED)
      } else if (phaseRef.current === 'clearing') {
        if (charIdxRef.current > 0) {
          charIdxRef.current--
          setDisplayText(COMMANDS[cmdIdxRef.current].slice(0, charIdxRef.current))
          schedule(tick, DELETE_SPEED)
        } else {
          // Move to next command
          cmdIdxRef.current = (cmdIdxRef.current + 1) % COMMANDS.length
          phaseRef.current = 'typing'
          schedule(tick, PAUSE_BEFORE_TYPE)
        }
      } else if (phaseRef.current === 'typing') {
        const cmd = COMMANDS[cmdIdxRef.current]
        if (charIdxRef.current < cmd.length) {
          charIdxRef.current++
          setDisplayText(cmd.slice(0, charIdxRef.current))
          schedule(tick, TYPING_SPEED)
        } else {
          // Finished typing — pause before clearing
          phaseRef.current = 'pause'
          schedule(tick, PAUSE_AFTER_TYPE)
        }
      }
    }

    // Start paused (first command already shown)
    schedule(tick, PAUSE_AFTER_TYPE)
    return () => { if (timerRef.current) clearTimeout(timerRef.current) }
  }, [])

  return (
    <div className="terminal-glass rounded-md w-full overflow-hidden select-none">
      {/* Title bar */}
      <div
        className="flex items-center gap-2 px-4 py-2.5 border-b border-[#1a1a1a]"
        style={{ background: 'rgba(10,10,14,0.98)' }}
      >
        <div className="flex gap-1.5">
          <div className="w-2.5 h-2.5 rounded-full bg-[#ff5f57] opacity-80" />
          <div className="w-2.5 h-2.5 rounded-full bg-[#febc2e] opacity-80" />
          <div className="w-2.5 h-2.5 rounded-full bg-[#28c840] opacity-80" />
        </div>
        <span
          className="flex-1 text-center text-[10px] text-[#444] tracking-[0.2em] uppercase"
          style={{ fontFamily: '"JetBrains Mono", monospace' }}
        >
          ciber — agent terminal
        </span>
        <div className="w-14" /> {/* balance the traffic lights */}
      </div>

      {/* Terminal body */}
      <div className="px-5 py-4">
        {/* Prompt history — two commands that ran before the current one */}
        <div className="mb-3 space-y-1.5 opacity-25 pointer-events-none">
          {[
            COMMANDS[(COMMANDS.length - 2) % COMMANDS.length],
            COMMANDS[(COMMANDS.length - 1) % COMMANDS.length],
          ].map((cmd, i) => (
            <div key={i} className="flex items-center gap-2 text-xs" style={{ fontFamily: '"JetBrains Mono", monospace' }}>
              <span className="text-[#00ff88]">›</span>
              <span className="text-[#555]">{cmd}</span>
            </div>
          ))}
        </div>

        {/* Active line */}
        <div
          className="flex items-center gap-2 text-sm"
          style={{ fontFamily: '"JetBrains Mono", monospace' }}
        >
          <span className="text-[#00ff88] text-base leading-none select-none">›</span>
          <span className="text-white/88">{displayText}</span>
          <span
            className="inline-block w-[9px] h-[1.05em] bg-[#00ff88] ml-px"
            style={{ animation: 'blink 1s step-end infinite' }}
          />
        </div>
      </div>
    </div>
  )
}
