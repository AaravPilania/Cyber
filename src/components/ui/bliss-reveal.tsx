import { useEffect, useRef, useState } from 'react'

export function BlissReveal() {
  const sectionRef = useRef<HTMLDivElement>(null)
  const bloomSkyRef = useRef<HTMLDivElement>(null)
  const bloomHillRef = useRef<HTMLDivElement>(null)

  // Blur values drive SVG filter stdDeviation — start high, go to 0
  const [skyBlur,   setSkyBlur]   = useState(28)
  const [hillBlur,  setHillBlur]  = useState(40)
  const [cloudBlur, setCloudBlur] = useState(22)
  const [progress,  setProgress]  = useState(0)
  const [textVis,   setTextVis]   = useState(false)

  useEffect(() => {
    const handleScroll = () => {
      if (!sectionRef.current) return
      const rect = sectionRef.current.getBoundingClientRect()
      // How far user has scrolled INTO this section
      const scrolled = -rect.top
      const scrollable = rect.height - window.innerHeight
      const p = Math.max(0, Math.min(1, scrolled / scrollable))

      setProgress(p)
      setSkyBlur((1 - p) * 28)
      setHillBlur((1 - p) * 40)
      setCloudBlur((1 - p) * 22)
      setTextVis(p > 0.6)
    }

    window.addEventListener('scroll', handleScroll, { passive: true })
    handleScroll()
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  const bloomScale = 0.4 + progress * 1.8
  const bloomOpacity = progress * 0.35

  return (
    <section ref={sectionRef} className="bliss-section">
      <div className="bliss-sticky">
        {/* Dark base */}
        <div className="bliss-base" />

        {/* SVG Bliss */}
        <svg
          className="bliss-svg"
          viewBox="0 0 1440 810"
          preserveAspectRatio="xMidYMid slice"
          aria-hidden="true"
        >
          <defs>
            {/* Sky gradient */}
            <linearGradient id="bliss-sky-grad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"   stopColor="#1464A5"/>
              <stop offset="40%"  stopColor="#2A7FC1"/>
              <stop offset="80%"  stopColor="#87CEEB"/>
              <stop offset="100%" stopColor="#B8E4F7"/>
            </linearGradient>

            {/* Back hill gradient */}
            <linearGradient id="bliss-hill-back-grad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"   stopColor="#78BB4A"/>
              <stop offset="100%" stopColor="#4A8C2A"/>
            </linearGradient>

            {/* Main hill gradient */}
            <linearGradient id="bliss-hill-grad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%"   stopColor="#6CB840"/>
              <stop offset="100%" stopColor="#3A7820"/>
            </linearGradient>

            {/* Sun glow in upper right */}
            <radialGradient id="bliss-sun" cx="72%" cy="28%" r="35%">
              <stop offset="0%"   stopColor="#ffffff" stopOpacity="0.55"/>
              <stop offset="60%"  stopColor="#87CEEB" stopOpacity="0.15"/>
              <stop offset="100%" stopColor="transparent" stopOpacity="0"/>
            </radialGradient>

            {/* Filters — expanded region to prevent blur clipping */}
            <filter id="bliss-f-sky" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation={skyBlur}/>
            </filter>
            <filter id="bliss-f-hills" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation={hillBlur}/>
            </filter>
            <filter id="bliss-f-clouds" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation={cloudBlur}/>
            </filter>
          </defs>

          {/* Sky */}
          <rect x="0" y="0" width="1440" height="810"
            fill="url(#bliss-sky-grad)" filter="url(#bliss-f-sky)"/>

          {/* Sun overlay */}
          <rect x="0" y="0" width="1440" height="810"
            fill="url(#bliss-sun)" style={{ opacity: progress }}/>

          {/* Back hills */}
          <path
            d="M-50,600 Q200,500 500,530 Q780,490 1050,515 Q1280,504 1490,518 L1490,810 L-50,810 Z"
            fill="url(#bliss-hill-back-grad)"
            filter="url(#bliss-f-hills)"
            opacity="0.85"
          />

          {/* Main rolling hill — XP characteristic shape */}
          <path
            d="M-50,680 Q80,640 220,630 Q380,610 520,572 Q610,548 680,558 Q820,585 1020,618 Q1240,638 1490,645 L1490,810 L-50,810 Z"
            fill="url(#bliss-hill-grad)"
            filter="url(#bliss-f-hills)"
          />

          {/* Cloud 1 — left */}
          <g filter="url(#bliss-f-clouds)" opacity="0.92">
            <ellipse cx="270" cy="172" rx="115" ry="52" fill="white"/>
            <ellipse cx="335" cy="148" rx="88"  ry="46" fill="white"/>
            <ellipse cx="200" cy="180" rx="72"  ry="40" fill="white"/>
            <ellipse cx="368" cy="168" rx="62"  ry="36" fill="white"/>
          </g>

          {/* Cloud 2 — right */}
          <g filter="url(#bliss-f-clouds)" opacity="0.88">
            <ellipse cx="1040" cy="128" rx="145" ry="58" fill="white"/>
            <ellipse cx="1120" cy="104" rx="108" ry="50" fill="white"/>
            <ellipse cx="955"  cy="142" rx="88"  ry="44" fill="white"/>
            <ellipse cx="1155" cy="118" rx="75"  ry="40" fill="white"/>
          </g>

          {/* Cloud 3 — small center */}
          <g filter="url(#bliss-f-clouds)" opacity="0.72">
            <ellipse cx="640" cy="215" rx="78"  ry="34" fill="white"/>
            <ellipse cx="695" cy="196" rx="58"  ry="28" fill="white"/>
            <ellipse cx="590" cy="222" rx="52"  ry="26" fill="white"/>
          </g>
        </svg>

        {/* Light bloom — sky (cold blue) */}
        <div
          ref={bloomSkyRef}
          className="bliss-bloom bliss-bloom-sky"
          style={{
            transform: `translate(-50%, -50%) scale(${bloomScale})`,
            opacity: bloomOpacity,
          }}
        />

        {/* Light bloom — hills (green-gold) */}
        <div
          ref={bloomHillRef}
          className="bliss-bloom bliss-bloom-hills"
          style={{
            transform: `translate(-50%, -50%) scale(${bloomScale * 0.9})`,
            opacity: bloomOpacity * 0.8,
          }}
        />

        {/* Reveal text */}
        <div className={`bliss-text ${textVis ? 'bliss-text-in' : ''}`}>
          <p className="bliss-tagline">It runs so you don't have to.</p>
          <p className="bliss-sub-tagline">CIBER — Windows automation, fully unleashed.</p>
        </div>
      </div>
    </section>
  )
}
