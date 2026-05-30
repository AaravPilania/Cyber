import { useState, useEffect, useRef } from 'react'

const CHARS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789@#$%<>[]{}|'

function randomChar() {
  return CHARS[Math.floor(Math.random() * CHARS.length)]
}

interface ScrambleTextProps {
  text: string
  delay?: number
  triggerOnView?: boolean
  scrambleColor?: string
  className?: string
  style?: React.CSSProperties
}

export default function ScrambleText({
  text,
  delay = 0,
  triggerOnView = false,
  scrambleColor = '#4fc3f7',
  className,
  style,
}: ScrambleTextProps) {
  const [chars, setChars] = useState<{ ch: string; resolved: boolean }[]>(
    () => text.split('').map(c => ({ ch: c === ' ' ? ' ' : randomChar(), resolved: false }))
  )
  const containerRef = useRef<HTMLSpanElement>(null)
  const hasRun       = useRef(false)
  const timersRef    = useRef<(ReturnType<typeof setTimeout> | ReturnType<typeof setInterval>)[]>([])

  function runScramble() {
    if (hasRun.current) return
    hasRun.current = true

    text.split('').forEach((target, i) => {
      let iters = 0
      const maxIters = 5 + i

      const timeout = setTimeout(() => {
        const interval = setInterval(() => {
          setChars(prev => {
            const next = [...prev]
            if (iters >= maxIters) {
              next[i] = { ch: target, resolved: true }
              clearInterval(interval)
            } else {
              next[i] = { ch: target === ' ' ? ' ' : randomChar(), resolved: false }
            }
            return next
          })
          iters++
        }, 38)
        timersRef.current.push(interval)
      }, delay + i * 28)

      timersRef.current.push(timeout)
    })
  }

  useEffect(() => {
    if (!triggerOnView) {
      runScramble()
      return
    }

    const el = containerRef.current
    if (!el) return

    const obs = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) { runScramble(); obs.disconnect() } },
      { threshold: 0.3 }
    )
    obs.observe(el)
    return () => {
      obs.disconnect()
      timersRef.current.forEach(clearInterval)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <span ref={containerRef} className={className} style={style} aria-label={text}>
      {chars.map(({ ch, resolved }, i) => (
        <span
          key={i}
          aria-hidden="true"
          style={{ color: resolved ? 'inherit' : scrambleColor }}
        >
          {ch}
        </span>
      ))}
    </span>
  )
}
