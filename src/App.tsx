import { useState } from 'react'
import IntroScreen from './components/IntroScreen'
import { HeroSection } from './components/ui/hero-section'
import { BlissReveal } from './components/ui/bliss-reveal'
import { InstallCTA } from './components/ui/install-cta'

export default function App() {
  const [introComplete, setIntroComplete] = useState(false)

  return (
    <>
      {/* Main site — renders immediately so Three.js boots during spiral intro */}
      <HeroSection />
      <BlissReveal />
      <InstallCTA />

      {/* Spiral intro overlay — covers everything until Enter is clicked */}
      {!introComplete && (
        <IntroScreen onEnter={() => setIntroComplete(true)} />
      )}
    </>
  )
}

