import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { SpiralAnimation } from './ui/spiral-animation'

interface Props {
  onEnter: () => void
}

export default function IntroScreen({ onEnter }: Props) {
  const [btnVisible, setBtnVisible] = useState(false)
  const [phase, setPhase] = useState<'idle' | 'exiting'>('idle')

  useEffect(() => {
    const t = setTimeout(() => setBtnVisible(true), 2200)
    return () => clearTimeout(t)
  }, [])

  const handleEnter = () => {
    setPhase('exiting')
    setTimeout(onEnter, 900)
  }

  return (
    <motion.div
      className="fixed inset-0 z-[100] bg-black overflow-hidden"
      animate={{ opacity: phase === 'exiting' ? 0 : 1 }}
      transition={{ duration: 0.9, ease: 'easeInOut' }}
    >
      {/* Spiral canvas fills screen */}
      <div className="absolute inset-0">
        <SpiralAnimation />
      </div>

      {/* CIBER label — top left, subtle */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 0.35 }}
        transition={{ delay: 0.8, duration: 1.5 }}
        className="absolute top-8 left-10 z-10"
        style={{ fontFamily: '"Chakra Petch", sans-serif' }}
      >
        <span className="text-white text-xs tracking-[0.4em] uppercase">CIBER</span>
      </motion.div>

      {/* Enter button */}
      {btnVisible && (
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 1.3, ease: [0.22, 1, 0.36, 1] }}
          className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-10 flex flex-col items-center gap-5"
        >
          <button
            onClick={handleEnter}
            className="text-white text-xl tracking-[0.28em] uppercase font-extralight transition-all duration-700 hover:tracking-[0.38em] animate-pulse focus:outline-none"
            style={{ fontFamily: '"Chakra Petch", sans-serif' }}
          >
            Enter
          </button>
          {/* thin horizontal line below */}
          <motion.div
            initial={{ scaleX: 0 }}
            animate={{ scaleX: 1 }}
            transition={{ delay: 0.4, duration: 1.2, ease: [0.22, 1, 0.36, 1] }}
            className="w-16 h-px bg-white opacity-25 origin-center"
          />
        </motion.div>
      )}
    </motion.div>
  )
}
