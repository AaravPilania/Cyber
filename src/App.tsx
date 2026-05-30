import HeroSection from './components/HeroSection'
import BlissReveal from './components/BlissReveal'
import InstallCTA from './components/InstallCTA'

export default function App() {
  return (
    <main style={{ background: '#0a0a0a', overflowX: 'hidden' }}>
      <HeroSection />
      <BlissReveal />
      <InstallCTA />
    </main>
  )
}
