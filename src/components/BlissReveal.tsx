import { useEffect, useRef } from 'react'

const HILL = 'M 0 660 C 280 510, 620 390, 880 375 C 1150 390, 1600 550, 1920 730 L 1920 1080 L 0 1080 Z'
const SKY  = 'M 0 0 L 1920 0 L 1920 730 C 1600 550, 1150 390, 880 375 C 620 390, 280 510, 0 660 Z'

export default function BlissReveal() {
  const outerRef      = useRef<HTMLDivElement>(null)
  const textRef       = useRef<HTMLDivElement>(null)
  const scrollHintRef = useRef<HTMLDivElement>(null)
  const skyBloomRef   = useRef<HTMLDivElement>(null)
  const hillBloomRef  = useRef<HTMLDivElement>(null)

  // SVG filter refs — update stdDeviation directly (fastest path)
  const skyBlurRef = useRef<SVGFEGaussianBlurElement>(null)
  const hilBlurRef = useRef<SVGFEGaussianBlurElement>(null)
  const c1BlurRef  = useRef<SVGFEGaussianBlurElement>(null)
  const c2BlurRef  = useRef<SVGFEGaussianBlurElement>(null)
  const c3BlurRef  = useRef<SVGFEGaussianBlurElement>(null)
  const c4BlurRef  = useRef<SVGFEGaussianBlurElement>(null)

  // SVG group refs — set opacity directly
  const skyGRef = useRef<SVGGElement>(null)
  const hilGRef = useRef<SVGGElement>(null)
  const c1Ref   = useRef<SVGGElement>(null)
  const c2Ref   = useRef<SVGGElement>(null)
  const c3Ref   = useRef<SVGGElement>(null)
  const c4Ref   = useRef<SVGGElement>(null)

  useEffect(() => {
    let rafId: number
    let pending = false

    const update = () => {
      pending = false
      const el = outerRef.current
      if (!el) return

      // Absolute page offset — reliable across all layouts
      const absTop = el.getBoundingClientRect().top + window.scrollY
      const travel = window.innerHeight * 2
      const raw = Math.max(0, Math.min(1, (window.scrollY - absTop) / travel))

      // Ease-in-out
      const p = raw < 0.5 ? 2 * raw * raw : -1 + (4 - 2 * raw) * raw

      // ── blur values (SVG user-unit space, viewBox 1920)
      const skyBlur = (Math.max(0, 26 * (1 - p))).toFixed(1)
      const hilBlur = (Math.max(0, 20 * (1 - p))).toFixed(1)
      const cBlur   = (Math.max(0, 17 * (1 - p))).toFixed(1)

      skyBlurRef.current?.setAttribute('stdDeviation', skyBlur)
      hilBlurRef.current?.setAttribute('stdDeviation', hilBlur)
      c1BlurRef.current?.setAttribute('stdDeviation', cBlur)
      c2BlurRef.current?.setAttribute('stdDeviation', cBlur)
      c3BlurRef.current?.setAttribute('stdDeviation', (Math.max(0, 17 * 1.1 * (1 - p))).toFixed(1))
      c4BlurRef.current?.setAttribute('stdDeviation', (Math.max(0, 17 * 0.85 * (1 - p))).toFixed(1))

      // ── opacity (sky/hill always slightly visible so section never looks dead)
      skyGRef.current?.setAttribute('opacity', Math.min(1, 0.12 + p * 0.88).toFixed(3))
      hilGRef.current?.setAttribute('opacity', Math.min(1, 0.10 + p * 0.90).toFixed(3))
      c1Ref.current?.setAttribute('opacity', Math.max(0, Math.min(1, (p - 0.05) / 0.7)).toFixed(3))
      c2Ref.current?.setAttribute('opacity', Math.max(0, Math.min(1, (p - 0.10) / 0.65)).toFixed(3))
      c3Ref.current?.setAttribute('opacity', Math.max(0, Math.min(1, (p - 0.08) / 0.75 * 0.9)).toFixed(3))
      c4Ref.current?.setAttribute('opacity', Math.max(0, Math.min(1, (p - 0.15) / 0.6 * 0.75)).toFixed(3))

      // ── bloom layers
      if (skyBloomRef.current) {
        skyBloomRef.current.style.opacity = Math.min(0.6, p * 0.75).toFixed(3)
        skyBloomRef.current.style.transform = `scale(${(0.3 + p * 0.7).toFixed(3)})`
      }
      if (hillBloomRef.current) {
        hillBloomRef.current.style.opacity = Math.min(0.5, p * 0.65).toFixed(3)
        hillBloomRef.current.style.transform = `scale(${(0.35 + p * 0.65).toFixed(3)})`
      }

      // ── text (fades in after 60% scroll)
      if (textRef.current) {
        const tp = Math.max(0, (raw - 0.6) / 0.4)
        textRef.current.style.opacity = tp.toFixed(3)
        textRef.current.style.transform = `translateY(${((1 - tp) * 30).toFixed(1)}px)`
      }

      // ── scroll hint
      if (scrollHintRef.current) {
        scrollHintRef.current.style.opacity = Math.max(0, 1 - raw * 8).toFixed(3)
      }
    }

    const onScroll = () => {
      if (!pending) {
        pending = true
        rafId = requestAnimationFrame(update)
      }
    }

    window.addEventListener('scroll', onScroll, { passive: true })
    update() // run once on mount
    return () => { window.removeEventListener('scroll', onScroll); cancelAnimationFrame(rafId) }
  }, [])

  return (
    <div ref={outerRef} style={{ height: '300vh' }}>
      <div
        className="sticky top-0 w-full"
        style={{ height: '100vh', background: '#000', overflow: 'hidden' }}
      >
        {/* ── Sky radial bloom */}
        <div
          ref={skyBloomRef}
          className="absolute inset-0 pointer-events-none"
          style={{
            background: 'radial-gradient(ellipse 80% 55% at 50% 15%, rgba(26,92,204,0.55) 0%, transparent 70%)',
            transformOrigin: 'center top',
            opacity: '0',
            transform: 'scale(0.3)',
          }}
        />

        {/* ── Hill glow bloom */}
        <div
          ref={hillBloomRef}
          className="absolute inset-0 pointer-events-none"
          style={{
            background: 'radial-gradient(ellipse 65% 45% at 46% 62%, rgba(106,175,40,0.45) 0%, transparent 70%)',
            transformOrigin: '46% 62%',
            opacity: '0',
            transform: 'scale(0.35)',
          }}
        />

        {/* ── SVG Bliss — uses SVG filter attr, NOT css filter (avoids clipping bug) */}
        <svg
          viewBox="0 0 1920 1080"
          style={{ position: 'absolute', inset: 0, width: '100%', height: '100%' }}
          preserveAspectRatio="xMidYMid slice"
        >
          <defs>
            {/* gradients */}
            <linearGradient id="g-sky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"   stopColor="#0b2d9c" />
              <stop offset="30%"  stopColor="#1a5cd4" />
              <stop offset="70%"  stopColor="#4899e8" />
              <stop offset="100%" stopColor="#9ed4f5" />
            </linearGradient>
            <linearGradient id="g-hill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"   stopColor="#96d940" />
              <stop offset="30%"  stopColor="#72be2a" />
              <stop offset="100%" stopColor="#3d6e18" />
            </linearGradient>
            <radialGradient id="g-ridge" cx="46%" cy="34%" r="40%">
              <stop offset="0%"   stopColor="#d0f060" stopOpacity="0.9" />
              <stop offset="100%" stopColor="#72be2a" stopOpacity="0" />
            </radialGradient>

            {/*
              Filters with expanded bounds so the blur never clips.
              x/y/width/height are % of the FILTER REGION (element bbox).
              Sky/hill fill the full viewport so -25%/150% gives plenty of room.
              Clouds are small so need bigger margin (-80%/260%).
            */}
            <filter id="f-sky"  x="-25%" y="-25%" width="150%" height="150%">
              <feGaussianBlur ref={skyBlurRef} in="SourceGraphic" stdDeviation="26" />
            </filter>
            <filter id="f-hil"  x="-25%" y="-25%" width="150%" height="150%">
              <feGaussianBlur ref={hilBlurRef} in="SourceGraphic" stdDeviation="20" />
            </filter>
            <filter id="f-c1"   x="-80%" y="-80%" width="260%" height="260%">
              <feGaussianBlur ref={c1BlurRef}  in="SourceGraphic" stdDeviation="17" />
            </filter>
            <filter id="f-c2"   x="-80%" y="-80%" width="260%" height="260%">
              <feGaussianBlur ref={c2BlurRef}  in="SourceGraphic" stdDeviation="17" />
            </filter>
            <filter id="f-c3"   x="-80%" y="-80%" width="260%" height="260%">
              <feGaussianBlur ref={c3BlurRef}  in="SourceGraphic" stdDeviation="19" />
            </filter>
            <filter id="f-c4"   x="-80%" y="-80%" width="260%" height="260%">
              <feGaussianBlur ref={c4BlurRef}  in="SourceGraphic" stdDeviation="14" />
            </filter>
          </defs>

          {/* Sky */}
          <g ref={skyGRef} filter="url(#f-sky)" opacity="0.12">
            <path d={SKY} fill="url(#g-sky)" />
          </g>

          {/* Hills + ridge highlight */}
          <g ref={hilGRef} filter="url(#f-hil)" opacity="0.10">
            <path d={HILL} fill="url(#g-hill)" />
            <path d={HILL} fill="url(#g-ridge)" />
          </g>

          {/* Cloud 1 — large, left */}
          <g ref={c1Ref} filter="url(#f-c1)" opacity="0">
            <circle cx="285" cy="235" r="60"  fill="white" fillOpacity="0.96" />
            <circle cx="345" cy="204" r="76"  fill="white" fillOpacity="0.98" />
            <circle cx="420" cy="222" r="64"  fill="white" fillOpacity="0.95" />
            <circle cx="478" cy="240" r="48"  fill="white" fillOpacity="0.90" />
            <circle cx="238" cy="244" r="50"  fill="white" fillOpacity="0.88" />
            <rect   x="232"  y="244" width="298" height="44" fill="white" fillOpacity="0.92" />
          </g>

          {/* Cloud 2 — upper center */}
          <g ref={c2Ref} filter="url(#f-c2)" opacity="0">
            <circle cx="856"  cy="172" r="56"  fill="white" fillOpacity="0.94" />
            <circle cx="918"  cy="148" r="70"  fill="white" fillOpacity="0.97" />
            <circle cx="990"  cy="164" r="60"  fill="white" fillOpacity="0.93" />
            <circle cx="1044" cy="180" r="44"  fill="white" fillOpacity="0.87" />
            <circle cx="805"  cy="182" r="46"  fill="white" fillOpacity="0.85" />
            <rect   x="798"   y="182" width="294" height="40" fill="white" fillOpacity="0.90" />
          </g>

          {/* Cloud 3 — right */}
          <g ref={c3Ref} filter="url(#f-c3)" opacity="0">
            <circle cx="1522" cy="218" r="50"  fill="white" fillOpacity="0.90" />
            <circle cx="1582" cy="196" r="62"  fill="white" fillOpacity="0.94" />
            <circle cx="1648" cy="214" r="54"  fill="white" fillOpacity="0.90" />
            <circle cx="1464" cy="228" r="42"  fill="white" fillOpacity="0.85" />
            <rect   x="1460"  y="228" width="242" height="38" fill="white" fillOpacity="0.88" />
          </g>

          {/* Cloud 4 — small, wispy */}
          <g ref={c4Ref} filter="url(#f-c4)" opacity="0">
            <circle cx="648" cy="274" r="36" fill="white" fillOpacity="0.80" />
            <circle cx="698" cy="258" r="46" fill="white" fillOpacity="0.84" />
            <circle cx="752" cy="272" r="38" fill="white" fillOpacity="0.80" />
            <rect   x="644"  y="272" width="150" height="30" fill="white" fillOpacity="0.78" />
          </g>
        </svg>

        {/* ── Reveal text */}
        <div
          ref={textRef}
          className="absolute inset-0 flex items-center justify-center pointer-events-none"
          style={{ opacity: '0', transform: 'translateY(30px)' }}
        >
          <h2
            className="font-bold text-white uppercase text-center"
            style={{
              fontFamily: '"Chakra Petch", sans-serif',
              fontSize: 'clamp(2.4rem, 7vw, 5.5rem)',
              letterSpacing: '0.02em',
              textShadow: '0 0 60px rgba(255,255,255,0.3), 0 2px 24px rgba(0,0,0,0.95)',
              lineHeight: 1.1,
            }}
          >
            It runs so you
            <br />
            don&apos;t have to.
          </h2>
        </div>

        {/* ── Scroll hint */}
        <div
          ref={scrollHintRef}
          className="absolute bottom-14 left-1/2 -translate-x-1/2 pointer-events-none flex flex-col items-center gap-2"
          style={{ opacity: '1' }}
        >
          <span
            className="text-[10px] tracking-[0.3em] uppercase text-[#555]"
            style={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
          >
            scroll
          </span>
          <div
            className="w-px h-8"
            style={{ background: 'linear-gradient(to bottom, #444, transparent)' }}
          />
        </div>
      </div>
    </div>
  )
}
