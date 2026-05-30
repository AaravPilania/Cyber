import { useEffect, useRef, useState } from 'react'

/* ─── Bliss SVG ──────────────────────────────────────────────────────── */
interface BlissSVGProps {
  skyBlur: number
  hillBlur: number
  cloudBlur: number
  skyOpacity: number
  hillOpacity: number
  cloudOpacity: number
  highlightOpacity: number
}

function BlissSVG({
  skyBlur,
  hillBlur,
  cloudBlur,
  skyOpacity,
  hillOpacity,
  cloudOpacity,
  highlightOpacity,
}: BlissSVGProps) {
  const hillPath =
    'M 0 660 C 280 510, 620 390, 880 375 C 1150 390, 1600 550, 1920 730 L 1920 1080 L 0 1080 Z'
  const skyPath =
    'M 0 0 L 1920 0 L 1920 730 C 1600 550, 1150 390, 880 375 C 620 390, 280 510, 0 660 Z'

  return (
    <svg
      viewBox="0 0 1920 1080"
      className="absolute inset-0 w-full h-full"
      preserveAspectRatio="xMidYMid slice"
      style={{ overflow: 'visible' }}
    >
      <defs>
        <linearGradient id="bg-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#0d2fa8" />
          <stop offset="35%" stopColor="#1a5ccc" />
          <stop offset="70%" stopColor="#4899e8" />
          <stop offset="100%" stopColor="#9ed4f5" />
        </linearGradient>

        <linearGradient id="bg-hill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#8fce40" />
          <stop offset="35%" stopColor="#6aaf28" />
          <stop offset="100%" stopColor="#3c6b14" />
        </linearGradient>

        <radialGradient id="hill-highlight" cx="46%" cy="34%" r="38%">
          <stop offset="0%" stopColor="#b5e84a" stopOpacity="0.85" />
          <stop offset="100%" stopColor="#6aaf28" stopOpacity="0" />
        </radialGradient>

        <radialGradient id="sky-sun" cx="60%" cy="18%" r="35%">
          <stop offset="0%" stopColor="#80cfff" stopOpacity="0.5" />
          <stop offset="100%" stopColor="#1a5ccc" stopOpacity="0" />
        </radialGradient>
      </defs>

      {/* Sky */}
      <g style={{ filter: `blur(${skyBlur}px)`, opacity: skyOpacity, willChange: 'filter' }}>
        <path d={skyPath} fill="url(#bg-sky)" />
        <path d={skyPath} fill="url(#sky-sun)" />
      </g>

      {/* Hills */}
      <g style={{ filter: `blur(${hillBlur}px)`, opacity: hillOpacity, willChange: 'filter' }}>
        <path d={hillPath} fill="url(#bg-hill)" />
      </g>

      {/* Hill highlight (bright green ridge) */}
      <g
        style={{
          filter: `blur(${hillBlur + 8}px)`,
          opacity: hillOpacity * highlightOpacity,
          willChange: 'filter',
        }}
      >
        <path d={hillPath} fill="url(#hill-highlight)" />
      </g>

      {/* Cloud 1 — large, left */}
      <g style={{ filter: `blur(${cloudBlur}px)`, opacity: cloudOpacity, willChange: 'filter' }}>
        <circle cx="285" cy="235" r="60" fill="white" fillOpacity="0.96" />
        <circle cx="345" cy="204" r="76" fill="white" fillOpacity="0.98" />
        <circle cx="420" cy="222" r="64" fill="white" fillOpacity="0.95" />
        <circle cx="478" cy="240" r="48" fill="white" fillOpacity="0.90" />
        <circle cx="238" cy="244" r="50" fill="white" fillOpacity="0.88" />
        <rect x="232" y="244" width="298" height="44" fill="white" fillOpacity="0.92" />
      </g>

      {/* Cloud 2 — medium, upper-center */}
      <g style={{ filter: `blur(${cloudBlur}px)`, opacity: cloudOpacity * 0.95, willChange: 'filter' }}>
        <circle cx="856" cy="172" r="56" fill="white" fillOpacity="0.94" />
        <circle cx="918" cy="148" r="70" fill="white" fillOpacity="0.97" />
        <circle cx="990" cy="164" r="60" fill="white" fillOpacity="0.93" />
        <circle cx="1044" cy="180" r="44" fill="white" fillOpacity="0.87" />
        <circle cx="805" cy="182" r="46" fill="white" fillOpacity="0.85" />
        <rect x="798" y="182" width="294" height="40" fill="white" fillOpacity="0.90" />
      </g>

      {/* Cloud 3 — right */}
      <g style={{ filter: `blur(${cloudBlur * 1.1}px)`, opacity: cloudOpacity * 0.88, willChange: 'filter' }}>
        <circle cx="1522" cy="218" r="50" fill="white" fillOpacity="0.90" />
        <circle cx="1582" cy="196" r="62" fill="white" fillOpacity="0.94" />
        <circle cx="1648" cy="214" r="54" fill="white" fillOpacity="0.90" />
        <circle cx="1464" cy="228" r="42" fill="white" fillOpacity="0.85" />
        <rect x="1460" y="228" width="242" height="38" fill="white" fillOpacity="0.88" />
      </g>

      {/* Cloud 4 — small wispy */}
      <g style={{ filter: `blur(${cloudBlur * 0.85}px)`, opacity: cloudOpacity * 0.72, willChange: 'filter' }}>
        <circle cx="648" cy="274" r="36" fill="white" fillOpacity="0.80" />
        <circle cx="698" cy="258" r="46" fill="white" fillOpacity="0.84" />
        <circle cx="752" cy="272" r="38" fill="white" fillOpacity="0.80" />
        <rect x="644" y="272" width="150" height="30" fill="white" fillOpacity="0.78" />
      </g>
    </svg>
  )
}

/* ─── Main component ─────────────────────────────────────────────────── */
export default function BlissReveal() {
  const outerRef = useRef<HTMLDivElement>(null)
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    let rafId: number

    const onScroll = () => {
      rafId = requestAnimationFrame(() => {
        const el = outerRef.current
        if (!el) return
        // Use getBoundingClientRect for reliable absolute document offset
        const top = el.getBoundingClientRect().top + window.scrollY
        const scrollDist = window.innerHeight * 2 // 200vh travel
        const p = Math.max(0, Math.min(1, (window.scrollY - top) / scrollDist))
        setProgress(p)
      })
    }

    window.addEventListener('scroll', onScroll, { passive: true })
    // Initialise on mount in case page loads mid-scroll
    onScroll()
    return () => {
      window.removeEventListener('scroll', onScroll)
      cancelAnimationFrame(rafId)
    }
  }, [])

  // Derived animation values
  const ease = (t: number) => t < 0.5 ? 2 * t * t : -1 + (4 - 2 * t) * t
  const ep = ease(progress)

  const skyBlur = Math.max(0, 38 * (1 - ep))
  const hillBlur = Math.max(0, 30 * (1 - ep))
  const cloudBlur = Math.max(0, 24 * (1 - ep))

  const skyOpacity = Math.min(1, ep * 1.35)
  const hillOpacity = Math.min(1, ep * 1.25)
  const cloudOpacity = Math.min(1, ep * 1.45)
  const highlightOpacity = Math.min(1, ep * 1.6)

  // Sky bloom
  const skyBloomOpacity = Math.min(0.55, ep * 0.7)
  const skyBloomScale = 0.35 + ep * 0.65

  // Hill glow
  const hillBloomOpacity = Math.min(0.45, ep * 0.6)
  const hillBloomScale = 0.4 + ep * 0.6

  // Text appears at 60%+ progress
  const textProgress = Math.max(0, (progress - 0.6) / 0.4)
  const textOpacity = textProgress
  const textY = (1 - textProgress) * 28

  return (
    // Outer div: 300vh total — sticky viewport travels 200vh inside it
    <div ref={outerRef} style={{ height: '300vh' }}>
      <div
        className="sticky top-0 w-full overflow-hidden"
        style={{ height: '100vh', background: '#000' }}
      >
        {/* Sky bloom radial */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background: `radial-gradient(ellipse 80% 55% at 50% 15%, rgba(26,92,204,${skyBloomOpacity}) 0%, transparent 70%)`,
            transform: `scale(${skyBloomScale})`,
            transformOrigin: 'center top',
          }}
        />

        {/* Hill glow radial */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background: `radial-gradient(ellipse 65% 45% at 46% 62%, rgba(106,175,40,${hillBloomOpacity}) 0%, transparent 70%)`,
            transform: `scale(${hillBloomScale})`,
            transformOrigin: '46% 62%',
          }}
        />

        {/* Cloud glow hint */}
        <div
          className="absolute inset-0 pointer-events-none"
          style={{
            background: `radial-gradient(ellipse 60% 30% at 22% 22%, rgba(200,230,255,${skyBloomOpacity * 0.4}) 0%, transparent 60%)`,
            opacity: cloudOpacity,
          }}
        />

        {/* Bliss SVG layers */}
        <BlissSVG
          skyBlur={skyBlur}
          hillBlur={hillBlur}
          cloudBlur={cloudBlur}
          skyOpacity={skyOpacity}
          hillOpacity={hillOpacity}
          cloudOpacity={cloudOpacity}
          highlightOpacity={highlightOpacity}
        />

        {/* Centered text */}
        <div
          className="absolute inset-0 flex items-center justify-center pointer-events-none"
          style={{ opacity: textOpacity, transform: `translateY(${textY}px)` }}
        >
          <div className="text-center px-4">
            <h2
              className="font-bold text-white uppercase leading-tight"
              style={{
                fontFamily: '"Chakra Petch", sans-serif',
                fontSize: 'clamp(2.4rem, 7vw, 5.5rem)',
                letterSpacing: '0.02em',
                textShadow:
                  '0 0 60px rgba(255,255,255,0.25), 0 2px 24px rgba(0,0,0,0.9)',
              }}
            >
              It runs so you
              <br />
              don't have to.
            </h2>
          </div>
        </div>

        {/* Scroll hint (visible before any scroll) */}
        <div
          className="absolute bottom-16 left-1/2 -translate-x-1/2 pointer-events-none flex flex-col items-center gap-2"
          style={{ opacity: Math.max(0, 1 - progress * 6) }}
        >
          <span
            className="text-[10px] tracking-[0.3em] uppercase text-[#444]"
            style={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
          >
            scroll
          </span>
          <div className="w-px h-8 bg-gradient-to-b from-[#333] to-transparent" />
        </div>
      </div>
    </div>
  )
}
