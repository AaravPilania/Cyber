import { useState } from 'react'
import IntroScreen from './components/IntroScreen'
import { HorizonHero } from './components/ui/horizon-hero-section'

export default function App() {
  const [introComplete, setIntroComplete] = useState(false)

  return (
    <>
      {/* Horizon hero — renders immediately so Three.js boots during spiral */}
      <HorizonHero />

      {/* Spiral intro overlay — covers everything until Enter is clicked */}
      {!introComplete && (
        <IntroScreen onEnter={() => setIntroComplete(true)} />
      )}
    </>
  )
}

