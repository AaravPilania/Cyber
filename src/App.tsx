import { useState } from 'react'
import IntroScreen from './components/IntroScreen'
import { HorizonHeroSection } from './components/ui/horizon-hero-section'

export default function App() {
  const [introComplete, setIntroComplete] = useState(false)

  return (
    <>
      {/* Horizon site — Three.js boots during the spiral intro */}
      <HorizonHeroSection />

      {/* Spiral intro overlay — unmounts after Enter */}
      {!introComplete && (
        <IntroScreen onEnter={() => setIntroComplete(true)} />
      )}
    </>
  )
}

