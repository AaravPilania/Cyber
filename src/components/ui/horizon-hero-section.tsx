import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { gsap } from 'gsap'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass'
import { GooeyText } from './gooey-text-morphing'

// ─── Types ────────────────────────────────────────────────────────────────────

interface ThreeState {
  scene: THREE.Scene | null
  camera: THREE.PerspectiveCamera | null
  renderer: THREE.WebGLRenderer | null
  composer: EffectComposer | null
  stars: THREE.Points[]
  nebula: THREE.Mesh | null
  mountains: THREE.Mesh[]
  animationId: number | null
  targetCameraX: number
  targetCameraY: number
  targetCameraZ: number
  locations: number[]
}

// ─── CIBER text content ───────────────────────────────────────────────────────

// Phrases per scroll section — driven by currentSection state
const SECTION_TEXTS: Record<number, string[]> = {
  0: ['YOUR PC.', 'YOUR RULES.', 'EXECUTE ANYTHING', 'AUTOMATE IT'],
  1: ['OPEN SPOTIFY', 'MUTE TEAMS', 'SEND STANDUP', 'COMPRESS FILES'],
  2: ['VOICE COMMANDS', 'SCHEDULED TASKS', 'APP CONTROL', 'IT RUNS FOR YOU.'],
}

const SECTION_SUBTITLES: Record<number, string> = {
  0: 'A Windows automation agent that executes anything you tell it to.',
  1: 'From music to messages — CIBER handles your digital life.',
  2: "It runs so you don't have to.",
}

// ─── Camera positions per section ────────────────────────────────────────────

const CAMERA_POSITIONS = [
  { x: 0, y: 30, z: 300 },
  { x: 0, y: 40, z: -50 },
  { x: 0, y: 50, z: -700 },
]

const TOTAL_SECTIONS = 2

// ─── Component ────────────────────────────────────────────────────────────────

export function HorizonHero() {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const scrollProgressRef = useRef<HTMLDivElement>(null)
  const menuRef = useRef<HTMLDivElement>(null)

  const smoothCameraPos = useRef({ x: 0, y: 30, z: 100 })

  const [scrollProgress, setScrollProgress] = useState(0)
  const [currentSection, setCurrentSection] = useState(0)
  const [isReady, setIsReady] = useState(false)

  // Subtitle fades out → text swaps → fades in on section change
  const [subtitleText, setSubtitleText] = useState(SECTION_SUBTITLES[0])
  const [subtitleVisible, setSubtitleVisible] = useState(false)

  useEffect(() => {
    setSubtitleVisible(false)
    const swap = setTimeout(() => {
      setSubtitleText(SECTION_SUBTITLES[currentSection])
      setSubtitleVisible(true)
    }, 280)
    return () => clearTimeout(swap)
  }, [currentSection])

  const threeRefs = useRef<ThreeState>({
    scene: null,
    camera: null,
    renderer: null,
    composer: null,
    stars: [],
    nebula: null,
    mountains: [],
    animationId: null,
    targetCameraX: 0,
    targetCameraY: 30,
    targetCameraZ: 300,
    locations: [],
  })

  // ── Three.js setup ──────────────────────────────────────────────────────────
  useEffect(() => {
    const refs = threeRefs.current
    if (!canvasRef.current) return

    refs.scene = new THREE.Scene()
    refs.scene.fog = new THREE.FogExp2(0x000000, 0.00025)

    refs.camera = new THREE.PerspectiveCamera(
      75,
      window.innerWidth / window.innerHeight,
      0.1,
      3000,
    )
    refs.camera.position.set(0, 20, 100)

    refs.renderer = new THREE.WebGLRenderer({
      canvas: canvasRef.current,
      antialias: true,
      alpha: true,
    })
    refs.renderer.setSize(window.innerWidth, window.innerHeight)
    refs.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    refs.renderer.toneMapping = THREE.ACESFilmicToneMapping
    refs.renderer.toneMappingExposure = 0.5

    refs.composer = new EffectComposer(refs.renderer)
    refs.composer.addPass(new RenderPass(refs.scene, refs.camera))
    refs.composer.addPass(
      new UnrealBloomPass(
        new THREE.Vector2(window.innerWidth, window.innerHeight),
        0.8, 0.4, 0.85,
      ),
    )

    // ── Stars (3 rotating layers) ─────────────────────────────────────────────
    const starCount = 5000
    for (let layer = 0; layer < 3; layer++) {
      const geo = new THREE.BufferGeometry()
      const positions = new Float32Array(starCount * 3)
      const colors = new Float32Array(starCount * 3)
      const sizes = new Float32Array(starCount)

      for (let j = 0; j < starCount; j++) {
        const radius = 200 + Math.random() * 800
        const theta = Math.random() * Math.PI * 2
        const phi = Math.acos(Math.random() * 2 - 1)
        positions[j * 3] = radius * Math.sin(phi) * Math.cos(theta)
        positions[j * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta)
        positions[j * 3 + 2] = radius * Math.cos(phi)

        const color = new THREE.Color()
        const roll = Math.random()
        if (roll < 0.7) color.setHSL(0, 0, 0.8 + Math.random() * 0.2)
        else if (roll < 0.9) color.setHSL(0.08, 0.5, 0.8)
        else color.setHSL(0.6, 0.5, 0.8)

        colors[j * 3] = color.r
        colors[j * 3 + 1] = color.g
        colors[j * 3 + 2] = color.b
        sizes[j] = Math.random() * 2 + 0.5
      }

      geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
      geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
      geo.setAttribute('size', new THREE.BufferAttribute(sizes, 1))

      const mat = new THREE.ShaderMaterial({
        uniforms: { time: { value: 0 }, depth: { value: layer } },
        vertexShader: `
          attribute float size;
          attribute vec3 color;
          varying vec3 vColor;
          uniform float time;
          uniform float depth;
          void main() {
            vColor = color;
            vec3 pos = position;
            float angle = time * 0.05 * (1.0 - depth * 0.3);
            mat2 rot = mat2(cos(angle), -sin(angle), sin(angle), cos(angle));
            pos.xy = rot * pos.xy;
            vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
            gl_PointSize = size * (300.0 / -mvPosition.z);
            gl_Position = projectionMatrix * mvPosition;
          }
        `,
        fragmentShader: `
          varying vec3 vColor;
          void main() {
            float d = length(gl_PointCoord - vec2(0.5));
            if (d > 0.5) discard;
            gl_FragColor = vec4(vColor, 1.0 - smoothstep(0.0, 0.5, d));
          }
        `,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })

      const points = new THREE.Points(geo, mat)
      refs.scene.add(points)
      refs.stars.push(points)
    }

    // ── Nebula ────────────────────────────────────────────────────────────────
    const nebulaMat = new THREE.ShaderMaterial({
      uniforms: {
        time: { value: 0 },
        color1: { value: new THREE.Color(0x0033ff) },
        color2: { value: new THREE.Color(0xff0066) },
        opacity: { value: 0.3 },
      },
      vertexShader: `
        varying vec2 vUv; varying float vElevation; uniform float time;
        void main() {
          vUv = uv; vec3 pos = position;
          float e = sin(pos.x * 0.01 + time) * cos(pos.y * 0.01 + time) * 20.0;
          pos.z += e; vElevation = e;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 color1; uniform vec3 color2; uniform float opacity; uniform float time;
        varying vec2 vUv; varying float vElevation;
        void main() {
          float m = sin(vUv.x * 10.0 + time) * cos(vUv.y * 10.0 + time);
          vec3 col = mix(color1, color2, m * 0.5 + 0.5);
          float alpha = opacity * (1.0 - length(vUv - 0.5) * 2.0);
          gl_FragColor = vec4(col, alpha * (1.0 + vElevation * 0.01));
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false,
    })

    const nebula = new THREE.Mesh(new THREE.PlaneGeometry(8000, 4000, 100, 100), nebulaMat)
    nebula.position.z = -1050
    refs.scene.add(nebula)
    refs.nebula = nebula

    // ── Mountains ─────────────────────────────────────────────────────────────
    const mtnLayers = [
      { distance: -50, height: 60, color: 0x1a1a2e, opacity: 1 },
      { distance: -100, height: 80, color: 0x16213e, opacity: 0.8 },
      { distance: -150, height: 100, color: 0x0f3460, opacity: 0.6 },
      { distance: -200, height: 120, color: 0x0a4668, opacity: 0.4 },
    ]

    mtnLayers.forEach((ml, index) => {
      const pts: THREE.Vector2[] = []
      for (let i = 0; i <= 50; i++) {
        const x = (i / 50 - 0.5) * 1000
        const y =
          Math.sin(i * 0.1) * ml.height +
          Math.sin(i * 0.05) * ml.height * 0.5 +
          Math.random() * ml.height * 0.2 - 100
        pts.push(new THREE.Vector2(x, y))
      }
      pts.push(new THREE.Vector2(5000, -300), new THREE.Vector2(-5000, -300))

      const m = new THREE.Mesh(
        new THREE.ShapeGeometry(new THREE.Shape(pts)),
        new THREE.MeshBasicMaterial({ color: ml.color, transparent: true, opacity: ml.opacity, side: THREE.DoubleSide }),
      )
      m.position.z = ml.distance
      m.position.y = ml.distance
      m.userData = { baseZ: ml.distance, index }
      refs.scene.add(m)
      refs.mountains.push(m)
    })

    refs.locations = refs.mountains.map(m => m.position.z)

    // ── Atmosphere ────────────────────────────────────────────────────────────
    const atmoMat = new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 } },
      vertexShader: `
        varying vec3 vNormal;
        void main() {
          vNormal = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        varying vec3 vNormal; uniform float time;
        void main() {
          float i = pow(0.7 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.0);
          vec3 atm = vec3(0.3, 0.6, 1.0) * i * (sin(time * 2.0) * 0.1 + 0.9);
          gl_FragColor = vec4(atm, i * 0.25);
        }
      `,
      side: THREE.BackSide,
      blending: THREE.AdditiveBlending,
      transparent: true,
    })
    refs.scene.add(new THREE.Mesh(new THREE.SphereGeometry(600, 32, 32), atmoMat))

    // ── Animation loop ────────────────────────────────────────────────────────
    const animate = () => {
      refs.animationId = requestAnimationFrame(animate)
      const t = Date.now() * 0.001

      refs.stars.forEach(sf => {
        ;(sf.material as THREE.ShaderMaterial).uniforms.time.value = t
      })
      if (refs.nebula) {
        ;(refs.nebula.material as THREE.ShaderMaterial).uniforms.time.value = t * 0.5
      }
      atmoMat.uniforms.time.value = t

      if (refs.camera) {
        const s = smoothCameraPos.current
        s.x += (refs.targetCameraX - s.x) * 0.05
        s.y += (refs.targetCameraY - s.y) * 0.05
        s.z += (refs.targetCameraZ - s.z) * 0.05
        refs.camera.position.x = s.x + Math.sin(t * 0.1) * 2
        refs.camera.position.y = s.y + Math.cos(t * 0.15) * 1
        refs.camera.position.z = s.z
        refs.camera.lookAt(0, 10, -600)
      }

      refs.mountains.forEach((mountain, i) => {
        const pf = 1 + i * 0.5
        mountain.position.x = Math.sin(t * 0.1) * 2 * pf
        mountain.position.y = 50 + Math.cos(t * 0.15) * pf
      })

      refs.composer?.render()
    }
    animate()

    setIsReady(true)

    const onResize = () => {
      if (!refs.camera || !refs.renderer || !refs.composer) return
      refs.camera.aspect = window.innerWidth / window.innerHeight
      refs.camera.updateProjectionMatrix()
      refs.renderer.setSize(window.innerWidth, window.innerHeight)
      refs.composer.setSize(window.innerWidth, window.innerHeight)
    }
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      if (refs.animationId != null) cancelAnimationFrame(refs.animationId)
      refs.stars.forEach(sf => {
        sf.geometry.dispose()
        ;(sf.material as THREE.ShaderMaterial).dispose()
      })
      refs.mountains.forEach(m => {
        m.geometry.dispose()
        ;(m.material as THREE.Material).dispose()
      })
      if (refs.nebula) {
        refs.nebula.geometry.dispose()
        ;(refs.nebula.material as THREE.Material).dispose()
      }
      atmoMat.dispose()
      refs.renderer?.dispose()
      refs.stars = []
      refs.mountains = []
      refs.nebula = null
    }
  }, [])

  // ── GSAP: menu + scroll-progress entrance only ──────────────────────────────
  useEffect(() => {
    if (!isReady) return

    gsap.set([menuRef.current, scrollProgressRef.current], { visibility: 'visible' })

    const tl = gsap.timeline()

    if (menuRef.current) {
      tl.from(menuRef.current, { x: -80, opacity: 0, duration: 1.2, ease: 'power3.out' })
    }
    if (scrollProgressRef.current) {
      tl.from(scrollProgressRef.current, { opacity: 0, y: 40, duration: 1, ease: 'power2.out' }, '-=0.6')
    }

    return () => { tl.kill() }
  }, [isReady])

  // ── Scroll → camera + section change ───────────────────────────────────────
  useEffect(() => {
    const handleScroll = () => {
      const scrollY = window.scrollY
      const maxScroll = document.documentElement.scrollHeight - window.innerHeight
      const progress = maxScroll > 0 ? Math.min(scrollY / maxScroll, 1) : 0

      setScrollProgress(progress)
      const newSection = Math.min(Math.floor(progress * TOTAL_SECTIONS), TOTAL_SECTIONS - 1)
      setCurrentSection(newSection)

      const refs = threeRefs.current
      const totalProgress = progress * TOTAL_SECTIONS
      const sectionProgress = totalProgress % 1

      const cur = CAMERA_POSITIONS[newSection] ?? CAMERA_POSITIONS[0]
      const nxt = CAMERA_POSITIONS[newSection + 1] ?? cur
      refs.targetCameraX = cur.x + (nxt.x - cur.x) * sectionProgress
      refs.targetCameraY = cur.y + (nxt.y - cur.y) * sectionProgress
      refs.targetCameraZ = cur.z + (nxt.z - cur.z) * sectionProgress

      refs.mountains.forEach((mountain, i) => {
        const speed = 1 + i * 0.9
        const targetZ = mountain.userData.baseZ + scrollY * speed * 0.5
        mountain.userData.targetZ = targetZ

        if (progress > 0.7) {
          mountain.position.z = 600000
        } else {
          mountain.position.z = refs.locations[i] ?? mountain.userData.baseZ
        }

        if (refs.nebula) {
          refs.nebula.position.z = (targetZ + progress * speed * 0.01) - 100
        }
      })

      if (refs.nebula && refs.mountains[3]) {
        refs.nebula.position.z = refs.mountains[3].position.z
      }
    }

    window.addEventListener('scroll', handleScroll)
    handleScroll()
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  // ── JSX ─────────────────────────────────────────────────────────────────────
  return (
    <div ref={containerRef} className="horizon-container">
      <canvas ref={canvasRef} className="horizon-canvas" />

      {/* Side menu */}
      <div ref={menuRef} className="horizon-side-menu" style={{ visibility: 'hidden' }}>
        <div className="horizon-menu-icon">
          <span /><span /><span />
        </div>
        <div className="horizon-vertical-text">CIBER</div>
      </div>

      {/* Gooey morphing text overlay — centered, scroll-driven */}
      <div className="horizon-hero-content">
        {/* GooeyText cycles through CIBER phrases for the current section */}
        <div className="horizon-gooey-wrapper">
          <GooeyText
            key={currentSection}
            texts={SECTION_TEXTS[currentSection] ?? SECTION_TEXTS[0]}
            morphTime={1.2}
            cooldownTime={1.8}
            className="w-full h-full"
            textStyle={{
              fontFamily: "'Chakra Petch', sans-serif",
              fontSize: 'clamp(2.2rem, 8vw, 6.5rem)',
              fontWeight: '700',
              letterSpacing: '0.06em',
              textTransform: 'uppercase',
              color: '#ffffff',
              whiteSpace: 'nowrap',
            }}
          />
        </div>

        {/* Subtitle — fades on section change */}
        <p
          className="horizon-subtitle-text"
          style={{ opacity: subtitleVisible ? 1 : 0 }}
        >
          {subtitleText}
        </p>
      </div>

      {/* Scroll progress */}
      <div ref={scrollProgressRef} className="horizon-scroll-progress" style={{ visibility: 'hidden' }}>
        <div className="horizon-scroll-text">SCROLL</div>
        <div className="horizon-progress-track">
          <div className="horizon-progress-fill" style={{ width: `${scrollProgress * 100}%` }} />
        </div>
        <div className="horizon-section-counter">
          {String(currentSection + 1).padStart(2, '0')} / {String(TOTAL_SECTIONS).padStart(2, '0')}
        </div>
      </div>

      {/* Scroll-height sections — no text, just camera travel distance */}
      <div className="horizon-scroll-sections">
        {[...Array(TOTAL_SECTIONS)].map((_, i) => (
          <section key={i} className="horizon-content-section" />
        ))}
      </div>
    </div>
  )
}
