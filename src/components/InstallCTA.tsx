import { useState } from 'react'
import { motion } from 'framer-motion'
import ScrambleText from './ScrambleText'

const FEATURES = ['voice commands', 'scheduled tasks', 'app control']

export default function InstallCTA() {
  const [copied, setCopied] = useState(false)
  const cmd = 'npx install ciber-agent'

  const copy = async () => {
    try { await navigator.clipboard.writeText(cmd) } catch { /* ignore */ }
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const slide = (delay = 0) => ({
    initial:     { opacity: 0, y: 32 },
    whileInView: { opacity: 1, y: 0 },
    viewport:    { once: true, margin: '-80px' },
    transition:  { duration: 0.65, ease: 'circOut' as const, delay },
  })

  return (
    <section
      className="relative flex flex-col items-center justify-center py-36 px-8 text-center"
      style={{ background: '#000', minHeight: '100vh', overflow: 'hidden' }}
    >
      {/* ── Dot grid — matches hero density */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          backgroundImage: 'radial-gradient(circle, rgba(0,255,136,0.045) 1px, transparent 1px)',
          backgroundSize: '30px 30px',
          zIndex: 0,
        }}
      />

      {/* ── Subtle grid lines */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          backgroundImage:
            'linear-gradient(rgba(255,255,255,0.012) 1px, transparent 1px), ' +
            'linear-gradient(90deg, rgba(255,255,255,0.012) 1px, transparent 1px)',
          backgroundSize: '88px 88px',
          zIndex: 0,
        }}
      />

      {/* ── Center ambient glow */}
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background: 'radial-gradient(ellipse 55% 45% at 50% 50%, rgba(0,255,136,0.04) 0%, transparent 65%)',
          zIndex: 0,
        }}
      />

      {/* Top separator */}
      <div
        className="absolute top-0 left-0 w-full h-px"
        style={{ background: 'linear-gradient(to right, transparent, #1a1a1a 30%, #00ff88 50%, #1a1a1a 70%, transparent)', zIndex: 1 }}
      />

      {/* ── Content */}
      <div className="relative z-[2] flex flex-col items-center w-full">

        {/* Label */}
        <motion.p {...slide(0)}
          className="uppercase tracking-[0.4em] text-xs mb-6"
          style={{ fontFamily: '"IBM Plex Sans", sans-serif', color: '#00ff88', opacity: 0.7 }}
        >
          Get started
        </motion.p>

        {/* Install command */}
        <motion.div {...slide(0)} className="w-full max-w-3xl">
          <button
            onClick={copy}
            className="group relative flex items-center gap-4 px-8 py-5 border rounded-sm cursor-pointer w-full justify-center"
            style={{
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: 'clamp(1.1rem, 2.8vw, 1.75rem)',
              color: '#00ff88',
              background: 'rgba(0,255,136,0.03)',
              borderColor: 'rgba(0,255,136,0.22)',
              transition: 'all 0.25s ease',
              whiteSpace: 'nowrap',
            }}
            onMouseEnter={e => {
              const el = e.currentTarget
              el.style.background = 'rgba(0,255,136,0.07)'
              el.style.borderColor = 'rgba(0,255,136,0.6)'
              el.style.boxShadow = '0 0 40px rgba(0,255,136,0.18), inset 0 0 20px rgba(0,255,136,0.05)'
            }}
            onMouseLeave={e => {
              const el = e.currentTarget
              el.style.background = 'rgba(0,255,136,0.03)'
              el.style.borderColor = 'rgba(0,255,136,0.22)'
              el.style.boxShadow = ''
            }}
            aria-label={cmd}
          >
            <span style={{ color: 'rgba(0,255,136,0.4)' }}>$</span>
            <ScrambleText
              text={cmd}
              triggerOnView
              scrambleColor="#ffffff"
              style={{ color: '#00ff88' }}
            />
            <span
              className="ml-auto text-xs tracking-widest uppercase transition-all duration-200"
              style={{
                color: copied ? '#00ff88' : 'rgba(0,255,136,0.35)',
                fontFamily: '"IBM Plex Sans", sans-serif',
                fontSize: '0.6rem',
              }}
            >
              {copied ? '✓ copied' : 'copy'}
            </span>
          </button>
        </motion.div>

        {/* Feature tags */}
        <motion.div {...slide(0.15)} className="flex items-center gap-3 mt-10 flex-wrap justify-center">
          {FEATURES.map((f, i) => (
            <span key={f} className="flex items-center gap-3">
              <span
                className="px-4 py-1.5 rounded-sm uppercase tracking-[0.25em] text-[0.65rem]"
                style={{
                  fontFamily: '"IBM Plex Sans", sans-serif',
                  color: '#888',
                  border: '1px solid #2a2a2a',
                  background: '#0d0d0d',
                }}
              >
                {f}
              </span>
              {i < FEATURES.length - 1 && (
                <span style={{ color: '#333', fontSize: '0.5rem' }}>◆</span>
              )}
            </span>
          ))}
        </motion.div>

        {/* GitHub star */}
        <motion.div {...slide(0.28)} className="mt-12">
          <a
            href="#"
            className="inline-flex items-center gap-3 px-6 py-3 rounded-sm border text-sm"
            style={{
              fontFamily: '"IBM Plex Sans", sans-serif',
              color: '#bbb',
              borderColor: '#2a2a2a',
              background: '#0d0d0d',
              textDecoration: 'none',
              transition: 'all 0.2s',
            }}
            onMouseEnter={e => {
              const el = e.currentTarget
              el.style.color = '#fff'
              el.style.borderColor = '#444'
            }}
            onMouseLeave={e => {
              const el = e.currentTarget
              el.style.color = '#bbb'
              el.style.borderColor = '#2a2a2a'
            }}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
              <path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0 1 12 6.844a9.59 9.59 0 0 1 2.504.337c1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.02 10.02 0 0 0 22 12.017C22 6.484 17.522 2 12 2z"/>
            </svg>
            Star on GitHub
            <span
              className="px-2 py-0.5 rounded-sm text-xs"
              style={{ background: '#1a1a1a', color: '#777', border: '1px solid #333' }}
            >
              ★ 0
            </span>
          </a>
        </motion.div>

        {/* Bottom line */}
        <motion.p
          {...slide(0.38)}
          className="mt-16 text-[0.72rem] uppercase tracking-[0.3em]"
          style={{ fontFamily: '"IBM Plex Sans", sans-serif', color: '#2d2d2d' }}
        >
          Built for Windows. Runs locally. No cloud required.
        </motion.p>
      </div>
    </section>
  )
}
