import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass'
import { GooeyText } from './gooey-text-morphing'

// ── Stable constants (outside component to avoid dep-churn) ──────────────────

const COMMANDS = [
  'open spotify and skip to next track',
  'mute Teams before the meeting starts',
  'send my standup update to Slack',
  'compress all screenshots from last week',
  'dim monitor · play lo-fi music',
]

const HERO_TEXTS = ['YOUR PC.', 'YOUR RULES.', 'EXECUTE ANYTHING.', 'AUTOMATE IT.']

// ── Typewriter hook ───────────────────────────────────────────────────────────

function useTypewriter() {
  const [display, setDisplay] = useState('')
  const [cmdIdx, setCmdIdx] = useState(0)
  const [phase, setPhase] = useState<'typing' | 'pausing' | 'deleting'>('typing')

  useEffect(() => {
    const cmd = COMMANDS[cmdIdx]
    let t: ReturnType<typeof setTimeout>

    if (phase === 'typing') {
      if (display.length < cmd.length) {
        t = setTimeout(() => setDisplay(cmd.slice(0, display.length + 1)), 60)
      } else {
        t = setTimeout(() => setPhase('pausing'), 2000)
      }
    } else if (phase === 'pausing') {
      t = setTimeout(() => setPhase('deleting'), 700)
    } else {
      if (display.length > 0) {
        t = setTimeout(() => setDisplay(d => d.slice(0, -1)), 32)
      } else {
        setCmdIdx(i => (i + 1) % COMMANDS.length)
        setPhase('typing')
      }
    }
    return () => clearTimeout(t)
  }, [display, cmdIdx, phase])

  return display
}

// ── Clock hook ────────────────────────────────────────────────────────────────

function useClock() {
  const [t, setT] = useState(new Date())
  useEffect(() => {
    const id = setInterval(() => setT(new Date()), 1000)
    return () => clearInterval(id)
  }, [])
  return t.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })
}

// ── Main component ────────────────────────────────────────────────────────────

export function HeroSection() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animIdRef = useRef<number | null>(null)
  const mouseRef = useRef({ x: 0, y: 0 })
  const smoothRef = useRef({ x: 0, y: 0 })

  const [copied, setCopied] = useState(false)
  const [cursorOn, setCursorOn] = useState(true)

  const typedText = useTypewriter()
  const clockStr = useClock()

  // Blinking cursor
  useEffect(() => {
    const id = setInterval(() => setCursorOn(v => !v), 530)
    return () => clearInterval(id)
  }, [])

  const handleCopy = () => {
    navigator.clipboard?.writeText('npx ciber install')
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  // ── Three.js ──────────────────────────────────────────────────────────────
  useEffect(() => {
    if (!canvasRef.current) return

    const scene = new THREE.Scene()
    scene.fog = new THREE.FogExp2(0x000000, 0.00012)

    const camera = new THREE.PerspectiveCamera(70, window.innerWidth / window.innerHeight, 0.1, 3000)
    camera.position.set(0, 0, 80)

    const renderer = new THREE.WebGLRenderer({ canvas: canvasRef.current, antialias: true })
    renderer.setSize(window.innerWidth, window.innerHeight)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.5
    renderer.setClearColor(0x000000)

    const composer = new EffectComposer(renderer)
    composer.addPass(new RenderPass(scene, camera))
    const bloom = new UnrealBloomPass(
      new THREE.Vector2(window.innerWidth, window.innerHeight),
      1.8, 0.5, 0.25,
    )
    composer.addPass(bloom)

    // ── Stars (3 rotating layers) ─────────────────────────────────────────
    const starPoints: THREE.Points[] = []
    for (let layer = 0; layer < 3; layer++) {
      const count = 2500
      const pos = new Float32Array(count * 3)
      const col = new Float32Array(count * 3)
      const sz = new Float32Array(count)

      for (let i = 0; i < count; i++) {
        const r = 250 + Math.random() * 750
        const theta = Math.random() * Math.PI * 2
        const phi = Math.acos(2 * Math.random() - 1)
        pos[i * 3]     = r * Math.sin(phi) * Math.cos(theta)
        pos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta)
        pos[i * 3 + 2] = r * Math.cos(phi)

        const c = new THREE.Color()
        const roll = Math.random()
        if (roll < 0.45) c.setHSL(0.62, 0.9, 0.85)       // blue
        else if (roll < 0.72) c.setHSL(0.76, 0.7, 0.88)  // purple
        else if (roll < 0.88) c.setHSL(0.5, 1.0, 0.85)   // cyan
        else c.setHSL(0, 0, 0.96)                          // white

        col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b
        sz[i] = 0.6 + Math.random() * 1.8
      }

      const geo = new THREE.BufferGeometry()
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
      geo.setAttribute('color',    new THREE.BufferAttribute(col, 3))
      geo.setAttribute('size',     new THREE.BufferAttribute(sz, 1))

      const mat = new THREE.ShaderMaterial({
        uniforms: { time: { value: 0 }, speed: { value: 0.025 + layer * 0.01 } },
        vertexShader: `
          attribute float size; attribute vec3 color;
          varying vec3 vColor; uniform float time; uniform float speed;
          void main() {
            vColor = color;
            vec3 p = position;
            float a = time * speed;
            float c = cos(a), s = sin(a);
            p.xy = vec2(c*p.x - s*p.y, s*p.x + c*p.y);
            vec4 mv = modelViewMatrix * vec4(p, 1.0);
            gl_PointSize = size * (200.0 / -mv.z);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vColor;
          void main() {
            float d = length(gl_PointCoord - 0.5);
            if (d > 0.5) discard;
            gl_FragColor = vec4(vColor, 1.0 - smoothstep(0.1, 0.5, d));
          }
        `,
        transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, vertexColors: true,
      })
      const pts = new THREE.Points(geo, mat)
      scene.add(pts)
      starPoints.push(pts)
    }

    // ── Nebula plane ──────────────────────────────────────────────────────
    const nebMat = new THREE.ShaderMaterial({
      uniforms: {
        time: { value: 0 },
        c1: { value: new THREE.Color(0x0011ee) },
        c2: { value: new THREE.Color(0xff0077) },
        c3: { value: new THREE.Color(0x00ddff) },
      },
      vertexShader: `
        varying vec2 vUv; uniform float time;
        void main() {
          vUv = uv;
          vec3 p = position;
          p.z += sin(p.x * 0.006 + time * 0.4) * cos(p.y * 0.006 + time * 0.25) * 28.0;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
        }
      `,
      fragmentShader: `
        varying vec2 vUv;
        uniform vec3 c1; uniform vec3 c2; uniform vec3 c3; uniform float time;
        void main() {
          vec2 uv = vUv - 0.5;
          float dist = length(uv);
          if (dist > 0.5) discard;
          float m1 = sin(uv.x * 8.0 + time * 0.35) * 0.5 + 0.5;
          float m2 = cos(uv.y * 6.0 + time * 0.28) * 0.5 + 0.5;
          float m3 = sin((uv.x + uv.y) * 5.0 + time * 0.2) * 0.5 + 0.5;
          vec3 col = mix(mix(c1, c2, m1), c3, m3 * 0.45);
          float alpha = (0.5 - dist) * 1.3;
          gl_FragColor = vec4(col, alpha * 0.65);
        }
      `,
      transparent: true, blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide, depthWrite: false,
    })
    const nebula = new THREE.Mesh(new THREE.PlaneGeometry(5000, 2500, 60, 60), nebMat)
    nebula.position.z = -550
    scene.add(nebula)

    // ── Tron grid ─────────────────────────────────────────────────────────
    const gridMat = new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 } },
      vertexShader: `
        varying vec2 vUv;
        void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
      `,
      fragmentShader: `
        varying vec2 vUv; uniform float time;
        void main() {
          vec2 g = fract(vUv * 40.0);
          float line = max(step(0.96, g.x), step(0.96, g.y));
          float yFade = vUv.y;
          float xFade = 1.0 - abs(vUv.x - 0.5) * 2.0;
          float pulse = sin(vUv.y * 28.0 - time * 3.0) * 0.5 + 0.5;
          vec3 col = mix(vec3(0.0, 0.25, 1.0), vec3(0.0, 0.85, 1.0), pulse);
          gl_FragColor = vec4(col, line * yFade * xFade * 0.5);
        }
      `,
      transparent: true, blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide, depthWrite: false,
    })
    const gridMesh = new THREE.Mesh(new THREE.PlaneGeometry(1600, 1200, 1, 1), gridMat)
    gridMesh.rotation.x = -Math.PI / 2.5
    gridMesh.position.set(0, -90, -80)
    scene.add(gridMesh)

    // ── Central orb + rings ────────────────────────────────────────────────
    const orbMat = new THREE.MeshBasicMaterial({ color: 0x00ffcc })
    const orb = new THREE.Mesh(new THREE.SphereGeometry(6, 32, 32), orbMat)
    orb.position.set(0, 0, -180)
    scene.add(orb)

    const rings: THREE.Mesh[] = []
    const ringDefs: [number, number][] = [
      [0x00ffcc, 18], [0x4466ff, 32], [0xff0088, 46],
    ]
    ringDefs.forEach(([color, radius], i) => {
      const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.65 - i * 0.08 })
      const ring = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.7, 8, 64), mat)
      ring.position.set(0, 0, -180)
      ring.userData.idx = i
      scene.add(ring)
      rings.push(ring)
    })

    // ── Mouse parallax ────────────────────────────────────────────────────
    const onMouse = (e: MouseEvent) => {
      mouseRef.current.x = (e.clientX / window.innerWidth - 0.5) * 2
      mouseRef.current.y = -(e.clientY / window.innerHeight - 0.5) * 2
    }
    window.addEventListener('mousemove', onMouse)

    // ── Animation loop ─────────────────────────────────────────────────────
    const animate = () => {
      animIdRef.current = requestAnimationFrame(animate)
      const t = Date.now() * 0.001

      starPoints.forEach(s => { ;(s.material as THREE.ShaderMaterial).uniforms.time.value = t })
      nebMat.uniforms.time.value = t * 0.5
      gridMat.uniforms.time.value = t

      rings.forEach((r, i) => {
        r.rotation.x = t * (0.25 + i * 0.08)
        r.rotation.y = t * (0.18 + i * 0.12)
      })

      const sm = smoothRef.current
      sm.x += (mouseRef.current.x - sm.x) * 0.05
      sm.y += (mouseRef.current.y - sm.y) * 0.05
      camera.position.x = sm.x * 16 + Math.sin(t * 0.08) * 2.5
      camera.position.y = sm.y * 9  + Math.cos(t * 0.11) * 1.5
      camera.lookAt(0, 0, -180)

      composer.render()
    }
    animate()

    const onResize = () => {
      camera.aspect = window.innerWidth / window.innerHeight
      camera.updateProjectionMatrix()
      renderer.setSize(window.innerWidth, window.innerHeight)
      composer.setSize(window.innerWidth, window.innerHeight)
    }
    window.addEventListener('resize', onResize)

    return () => {
      if (animIdRef.current != null) cancelAnimationFrame(animIdRef.current)
      window.removeEventListener('mousemove', onMouse)
      window.removeEventListener('resize', onResize)
      starPoints.forEach(s => {
        s.geometry.dispose()
        ;(s.material as THREE.ShaderMaterial).dispose()
      })
      rings.forEach(r => {
        r.geometry.dispose()
        const mat = r.material
        if (Array.isArray(mat)) mat.forEach(m => m.dispose())
        else mat.dispose()
      })
      orb.geometry.dispose(); orbMat.dispose()
      nebula.geometry.dispose(); nebMat.dispose()
      gridMesh.geometry.dispose(); gridMat.dispose()
      renderer.dispose()
    }
  }, [])

  return (
    <section className="hero-section">
      {/* Three.js canvas */}
      <canvas ref={canvasRef} className="hero-canvas" />

      {/* CRT scanlines */}
      <div className="scanlines" />

      {/* Nav */}
      <nav className="ciber-nav">
        <span className="ciber-logo">CIBER</span>
        <div className="ciber-nav-links">
          <a href="#" className="ciber-nav-link">GitHub</a>
          <a href="#" className="ciber-nav-link">Docs</a>
          <a href="#" className="ciber-nav-link">Discord</a>
        </div>
      </nav>

      {/* Centre content — pointer-events enabled */}
      <div className="hero-content">
        {/* GooeyText headline */}
        <div className="hero-gooey-wrapper">
          <GooeyText
            texts={HERO_TEXTS}
            morphTime={1.2}
            cooldownTime={2.0}
            className="w-full h-full"
            textStyle={{
              fontFamily: "'Chakra Petch', sans-serif",
              fontSize: 'clamp(2.6rem, 7.5vw, 6.5rem)',
              fontWeight: '700',
              letterSpacing: '0.07em',
              color: '#ffffff',
              whiteSpace: 'nowrap',
            }}
          />
        </div>

        <p className="hero-subtitle">
          A Windows automation agent that executes anything you tell it to.
        </p>

        {/* Terminal window */}
        <div className="terminal-window">
          <div className="terminal-titlebar">
            <div className="terminal-dots">
              <span className="term-dot dot-red" />
              <span className="term-dot dot-yellow" />
              <span className="term-dot dot-green" />
            </div>
            <span className="terminal-title-text">CIBER AGENT — PowerShell</span>
            <div style={{ width: 52 }} />
          </div>
          <div className="terminal-body">
            <div className="terminal-line">
              <span className="term-prompt">PS C:\Users\you&gt;&nbsp;</span>
              <span className="term-cmd">{typedText}</span>
              <span className="term-cursor" style={{ opacity: cursorOn ? 1 : 0 }}>█</span>
            </div>
          </div>
        </div>

        {/* CTA */}
        <button className="cta-btn" onClick={handleCopy}>
          <span className="cta-bracket">[&nbsp;</span>
          <span className="cta-cmd-text">npx ciber install</span>
          <span className="cta-bracket">&nbsp;]</span>
          <span className="cta-tag">{copied ? '✓ copied' : 'click to copy'}</span>
        </button>
      </div>

      {/* Windows taskbar */}
      <div className="taskbar">
        {/* Start */}
        <button className="tb-start">
          <svg width="14" height="14" viewBox="0 0 88 88" fill="none" aria-hidden="true">
            <rect x="0"  y="0"  width="40" height="40" rx="2" fill="#F25022"/>
            <rect x="48" y="0"  width="40" height="40" rx="2" fill="#7FBA00"/>
            <rect x="0"  y="48" width="40" height="40" rx="2" fill="#00A4EF"/>
            <rect x="48" y="48" width="40" height="40" rx="2" fill="#FFB900"/>
          </svg>
          <span>Start</span>
        </button>

        <div className="tb-sep" />

        {/* Open app */}
        <button className="tb-app tb-app-active" aria-label="Terminal">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none"
            stroke="#00ff88" strokeWidth="2.5" strokeLinecap="round">
            <polyline points="4 17 10 11 4 5"/>
            <line x1="12" y1="19" x2="20" y2="19"/>
          </svg>
        </button>

        <div style={{ flex: 1 }} />

        {/* System tray */}
        <div className="tb-tray">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
            stroke="rgba(255,255,255,0.5)" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <path d="M5 12.55a11 11 0 0 1 14.08 0M1.42 9a16 16 0 0 1 21.16 0M8.53 16.11a6 6 0 0 1 6.95 0M12 20h.01"/>
          </svg>
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none"
            stroke="rgba(255,255,255,0.5)" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
            <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
          </svg>
          <span className="tb-clock">{clockStr}</span>
        </div>
      </div>
    </section>
  )
}
