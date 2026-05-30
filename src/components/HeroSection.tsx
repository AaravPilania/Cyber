import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import Terminal from './Terminal'
import TaskBar from './TaskBar'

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
      style={{ background: '#0a0a0a' }}
    >
      {/* Subtle radial vignette */}
      <div
        className="absolute inset-0 pointer-events-none z-[1]"
        style={{
          background:
            'radial-gradient(ellipse 80% 70% at 50% 50%, transparent 30%, rgba(0,0,0,0.55) 100%)',
        }}
      />

      {/* Ambient green glow — very subtle, bottom-center */}
      <div
        className="absolute bottom-0 left-1/2 -translate-x-1/2 pointer-events-none z-[1]"
        style={{
          width: '600px',
          height: '300px',
          background:
            'radial-gradient(ellipse 100% 100%, rgba(0,255,136,0.04) 0%, transparent 70%)',
          filter: 'blur(40px)',
        }}
      />

      {/* Main content */}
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
            className="mt-5 text-[clamp(0.85rem,1.4vw,1.05rem)] text-[#606060] leading-relaxed max-w-sm mx-auto"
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
