import { useState } from 'react'
import HeroSection from './components/HeroSection'
import BlissReveal from './components/BlissReveal'
import InstallCTA from './components/InstallCTA'
import IntroScreen from './components/IntroScreen'

export default function App() {
  // No sessionStorage — shows on every load/hard refresh by design
  const [introComplete, setIntroComplete] = useState(false)

  return (
    <>
      {/* Main site renders immediately so Three.js initializes during spiral */}
      <main style={{ background: '#050508', overflowX: 'hidden' }}>
        <HeroSection />
        <BlissReveal />
        <InstallCTA />
      </main>

      {/* Intro overlay — covers everything until Enter is clicked */}
      {!introComplete && (
        <IntroScreen onEnter={() => setIntroComplete(true)} />
      )}
    </>
  )
}

