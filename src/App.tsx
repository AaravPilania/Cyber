import { useState, useEffect } from 'react';
import { SpiralAnimation } from './components/ui/spiral-animation';
import { Component as HorizonHero } from './components/ui/horizon-hero-section';

export default function App() {
  const [entered, setEntered] = useState(false);
  const [startVisible, setStartVisible] = useState(false);
  const [fadingOut, setFadingOut] = useState(false);

  useEffect(() => {
    if (!entered) {
      const timer = setTimeout(() => setStartVisible(true), 2000);
      return () => clearTimeout(timer);
    }
  }, [entered]);

  const handleEnter = () => {
    setFadingOut(true);
    setTimeout(() => setEntered(true), 900);
  };

  if (entered) return <HorizonHero />;

  return (
    <div
      className="fixed inset-0 w-full h-full overflow-hidden bg-black"
      style={{ transition: 'opacity 0.9s ease', opacity: fadingOut ? 0 : 1 }}
    >
      <div className="absolute inset-0">
        <SpiralAnimation />
      </div>

      <div
        className={`absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-10 transition-all duration-[1500ms] ease-out ${
          startVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-4'
        }`}
      >
        <button
          onClick={handleEnter}
          className="text-white text-2xl tracking-[0.2em] uppercase font-extralight transition-all duration-700 hover:tracking-[0.3em] animate-pulse"
        >
          Enter
        </button>
      </div>
    </div>
  );
}

