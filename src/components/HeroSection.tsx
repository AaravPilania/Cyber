import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import Terminal from './Terminal'
import TaskBar from './TaskBar'
import RotateWord from './RotateWord'
import CosmicBackground from './CosmicBackground'

const STATUS_WORDS = ['automating...', 'executing...', 'monitoring...', 'on standby.']

export default function HeroSection() {
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText('npx install ciber').catch(() => {})
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <section
      className="relative w-full h-screen overflow-hidden scanlines"
      style={{ background: '#050508' }}
    >
      {/* ── Three.js cosmic starfield background */}
      <CosmicBackground />

      {/* ── Dot grid — terminal-green tinted, very low opacity */}
      <div
        className="absolute inset-0 pointer-events-none z-[2]"
        style={{
          backgroundImage: 'radial-gradient(circle, rgba(0,255,136,0.07) 1px, transparent 1px)',
          backgroundSize: '30px 30px',
        }}
      />

      {/* ── Structural grid lines */}
      <div
        className="absolute inset-0 pointer-events-none z-[2]"
        style={{
          backgroundImage:
            'linear-gradient(rgba(255,255,255,0.018) 1px, transparent 1px), ' +
            'linear-gradient(90deg, rgba(255,255,255,0.018) 1px, transparent 1px)',
          backgroundSize: '88px 88px',
        }}
      />

      {/* ── Radial vignette */}
      <div
        className="absolute inset-0 pointer-events-none z-[3]"
        style={{
          background:
            'radial-gradient(ellipse 80% 70% at 50% 50%, transparent 30%, rgba(0,0,0,0.58) 100%)',
        }}
      />

      {/* ── Ambient green glow — very subtle, bottom-center */}
      <div
        className="absolute bottom-0 left-1/2 -translate-x-1/2 pointer-events-none z-[2]"
        style={{
          width: '600px',
          height: '300px',
          background:
            'radial-gradient(ellipse 100% 100%, rgba(0,255,136,0.05) 0%, transparent 70%)',
          filter: 'blur(40px)',
        }}
      />

      {/* ── Status badge top-left — Anvil-style topbar */}
      <div
        className="absolute top-0 left-0 right-0 z-[10] flex items-center justify-between px-6 py-4 pointer-events-none"
      >
        <div className="flex items-center gap-3">
          {/* Status dot */}
          <span
            className="inline-block w-1.5 h-1.5 rounded-full bg-[#00ff88]"
            style={{ boxShadow: '0 0 6px #00ff88' }}
          />
          <span
            className="text-[10px] tracking-[0.28em] uppercase text-[#444]"
            style={{ fontFamily: '"JetBrains Mono", monospace' }}
          >
            ciber
          </span>
          <span
            className="text-[10px] tracking-[0.12em] text-[#2a2a2a]"
            style={{ fontFamily: '"JetBrains Mono", monospace' }}
          >
            —
          </span>
          <span
            className="text-[10px] tracking-[0.06em]"
            style={{ fontFamily: '"JetBrains Mono", monospace', minWidth: '120px' }}
          >
            <RotateWord words={STATUS_WORDS} interval={2800} />
          </span>
        </div>

        <span
          className="text-[10px] tracking-[0.2em] uppercase text-[#2c2c2c]"
          style={{ fontFamily: '"JetBrains Mono", monospace' }}
        >
          v1.0.0-beta
        </span>
      </div>

      {/* ── Main content */}
      <div className="relative z-10 h-full flex flex-col items-center justify-center pb-14 px-4">

        {/* Headline */}
        <div className="text-center mb-7">
          <h1
            className="text-[clamp(3.2rem,10vw,7.5rem)] font-bold text-white leading-[0.92] tracking-[0.03em] uppercase"
            style={{ fontFamily: '"Chakra Petch", sans-serif' }}
          >
            Your PC.
            <br />
            <span style={{ color: '#f0f0f0' }}>Your Rules.</span>
          </h1>

          <p
            className="mt-5 text-[clamp(0.85rem,1.4vw,1.05rem)] text-[#555] leading-relaxed max-w-sm mx-auto"
            style={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 300 }}
          >
            A Windows automation agent that executes
            <br />
            anything you tell it to.
          </p>
        </div>

        {/* Terminal — gentle floating */}
        <motion.div
          className="w-full max-w-[580px] mb-7"
          animate={{ y: [0, -5, 0] }}
          transition={{ duration: 5, repeat: Infinity, ease: 'easeInOut' }}
        >
          <Terminal />
        </motion.div>

        {/* CTA */}
        <button
          onClick={handleCopy}
          className="cta-btn rounded-sm px-6 py-2.5 cursor-pointer"
          style={{ fontFamily: '"JetBrains Mono", monospace' }}
        >
          <AnimatePresence mode="wait" initial={false}>
            {copied ? (
              <motion.span
                key="copied"
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                className="text-[#00ff88] text-sm"
              >
                [ ✓ copied to clipboard ]
              </motion.span>
            ) : (
              <motion.span
                key="cmd"
                initial={{ opacity: 0, y: 4 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                className="text-[#777] hover:text-[#00ff88] transition-colors text-sm"
              >
                [ npx install ciber ]
              </motion.span>
            )}
          </AnimatePresence>
        </button>
      </div>

      <TaskBar />
    </section>
  )
}
