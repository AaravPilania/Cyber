import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'

const features = ['voice commands', 'scheduled tasks', 'app control']

function GitHubIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="currentColor" className="w-4 h-4">
      <path
        fillRule="evenodd"
        clipRule="evenodd"
        d="M10 .5a9.5 9.5 0 1 0 0 19A9.5 9.5 0 0 0 10 .5ZM10 2a8 8 0 1 1 0 16A8 8 0 0 1 10 2Zm.5 4.75-1.25 2.53-2.79.41 2.02 1.97-.48 2.78L10.5 12.9l2.49 1.54-.48-2.78 2.02-1.97-2.79-.41L10.5 6.75Z"
      />
    </svg>
  )
}

function StarIcon() {
  return (
    <svg viewBox="0 0 16 16" fill="currentColor" className="w-3.5 h-3.5">
      <path d="M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 11.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z" />
    </svg>
  )
}

export default function InstallCTA() {
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText('npx install ciber').catch(() => {})
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <section
      className="relative min-h-screen flex flex-col items-center justify-center px-4 py-28"
      style={{ background: '#000' }}
    >
      {/* Top separator */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-32 h-px"
        style={{ background: 'linear-gradient(to right, transparent, #1e1e1e, transparent)' }}
      />

      {/* Ambient glow */}
      <div
        className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none"
        style={{
          width: '500px',
          height: '500px',
          background: 'radial-gradient(ellipse, rgba(0,255,136,0.03) 0%, transparent 65%)',
          filter: 'blur(30px)',
        }}
      />

      <div className="relative z-10 text-center max-w-2xl w-full">

        {/* Main install command */}
        <motion.div
          className="cursor-pointer inline-block group"
          onClick={handleCopy}
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
          transition={{ type: 'spring', stiffness: 400, damping: 20 }}
        >
          <p
            className="font-medium text-white/90 group-hover:text-white transition-colors duration-200"
            style={{
              fontFamily: '"JetBrains Mono", monospace',
              fontSize: 'clamp(1.3rem, 4vw, 2.8rem)',
              letterSpacing: '-0.01em',
            }}
          >
            <span style={{ color: '#444' }}>$ </span>
            npx install{' '}
            <span style={{ color: '#00ff88' }}>ciber</span>
          </p>

          <AnimatePresence mode="wait" initial={false}>
            <motion.p
              key={copied ? 'copied' : 'click'}
              initial={{ opacity: 0, y: 3 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -3 }}
              transition={{ duration: 0.15 }}
              className="text-xs mt-2"
              style={{
                fontFamily: '"JetBrains Mono", monospace',
                color: copied ? '#00ff88' : '#363636',
              }}
            >
              {copied ? '✓ copied' : '// click to copy'}
            </motion.p>
          </AnimatePresence>
        </motion.div>

        {/* Feature tags */}
        <div className="flex items-center justify-center gap-8 mt-12 mb-10">
          {features.map((f, i) => (
            <span
              key={i}
              className="text-[10px] uppercase tracking-[0.22em] text-[#444]"
              style={{ fontFamily: '"IBM Plex Sans", sans-serif', fontWeight: 500 }}
            >
              {f}
            </span>
          ))}
        </div>

        {/* Divider dots */}
        <div className="flex items-center justify-center gap-1.5 mb-10">
          {[0, 1, 2].map(i => (
            <div key={i} className="w-1 h-1 rounded-full bg-[#222]" />
          ))}
        </div>

        {/* GitHub star */}
        <motion.a
          href="https://github.com"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-2.5 px-4 py-2 rounded text-[#666] text-xs hover:text-[#aaa] transition-all duration-200 no-underline"
          style={{
            fontFamily: '"JetBrains Mono", monospace',
            border: '1px solid #1e1e1e',
          }}
          whileHover={{
            borderColor: '#333',
            boxShadow: '0 0 20px rgba(255,255,255,0.03)',
          }}
        >
          <GitHubIcon />
          <span>Star on GitHub</span>
          <span className="text-[#2e2e2e] mx-0.5">·</span>
          <StarIcon />
          <span className="text-[#555]">2.1k</span>
        </motion.a>

        {/* Footer note */}
        <p
          className="mt-16 text-[9px] text-[#2a2a2a] tracking-[0.3em] uppercase"
          style={{ fontFamily: '"IBM Plex Sans", sans-serif' }}
        >
          Built for Windows · Runs local · No telemetry
        </p>
      </div>
    </section>
  )
}
