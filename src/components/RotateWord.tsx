import { useState, useEffect } from 'react'

interface RotateWordProps {
  words: string[]
  interval?: number
  accentColor?: string
}

export default function RotateWord({ words, interval = 2600, accentColor = '#00ff88' }: RotateWordProps) {
  const [gen, setGen] = useState(0)
  const [idx, setIdx] = useState(0)

  useEffect(() => {
    const t = setInterval(() => {
      setIdx(i => (i + 1) % words.length)
      setGen(g => g + 1)
    }, interval)
    return () => clearInterval(t)
  }, [words.length, interval])

  const word = words[idx]
  return (
    <span style={{ color: accentColor, fontStyle: 'normal' }} aria-label={word}>
      {word.split('').map((ch, ci) => (
        <span
          key={`${gen}-${ci}`}
          aria-hidden="true"
          className="rw-char"
          style={{ animationDelay: `${ci * 0.034}s` }}
        >
          {ch === ' ' ? '\u00A0' : ch}
        </span>
      ))}
    </span>
  )
}
