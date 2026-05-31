'use client'
import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer'
import { RenderPass } from 'three/addons/postprocessing/RenderPass'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass'
import { gsap } from 'gsap'
import { GooeyText } from './gooey-text-morphing'

const TITLES = ['HORIZON', 'COSMOS', 'INFINITY']

const MOUNTAIN_LAYERS = [
  { distance: -50,  height: 120, color: 0x1a1a2e, opacity: 1.0, segments: 60 },
  { distance: -100, height: 100, color: 0x16213e, opacity: 0.8, segments: 50 },
  { distance: -150, height: 80,  color: 0x0f3460, opacity: 0.6, segments: 40 },
  { distance: -200, height: 60,  color: 0x0a4668, opacity: 0.4, segments: 30 },
]

const SECTIONS = [
  { cam: { x: 0, y: 30, z: 300 }, subtitle: 'The AI that runs your Windows PC — so you can run the world.' },
  { cam: { x: 0, y: 40, z: -50 }, subtitle: 'Speak. Type. Think. CIBER acts.' },
  { cam: { x: 0, y: 50, z: -700 }, subtitle: 'From open apps to full workflows — total control.' },
]

export function HorizonHeroSection() {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLDivElement>(null)
  const stickyRef = useRef<HTMLDivElement>(null)
  const subtitleRef = useRef<HTMLSpanElement>(null)
  const progressRef = useRef<HTMLDivElement>(null)
  const counterRef = useRef<HTMLSpanElement>(null)

  // Three.js refs
  const sceneRef = useRef<THREE.Scene | null>(null)
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null)
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null)
  const composerRef = useRef<EffectComposer | null>(null)
  const starsRef = useRef<THREE.Points[]>([])
  const nebulaRef = useRef<THREE.Points | null>(null)
  const mountainsRef = useRef<THREE.Mesh[]>([])
  const origZRef = useRef<number[]>([])
  const animIdRef = useRef<number>(0)

  // Camera smoothing
  const smoothCamRef = useRef({ x: 0, y: 30, z: 100 })
  const targetCamRef = useRef<{ x: number; y: number; z: number } | undefined>(undefined)
  const sectionRef = useRef(0)

  useEffect(() => {
    const container = containerRef.current
    const canvas = canvasRef.current
    const sticky = stickyRef.current
    if (!container || !canvas || !sticky) return

    // ─────────── Scene setup ───────────
    const scene = new THREE.Scene()
    scene.fog = new THREE.FogExp2(0x000000, 0.002)
    sceneRef.current = scene

    const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 2000)
    camera.position.z = 100
    camera.position.y = 20
    cameraRef.current = camera

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setSize(window.innerWidth, window.innerHeight)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 0.5
    rendererRef.current = renderer
    canvas.appendChild(renderer.domElement)

    // ─────────── Postprocessing ───────────
    const composer = new EffectComposer(renderer)
    composer.addPass(new RenderPass(scene, camera))
    const bloomPass = new UnrealBloomPass(
      new THREE.Vector2(window.innerWidth, window.innerHeight),
      0.8, 0.4, 0.85
    )
    composer.addPass(bloomPass)
    composerRef.current = composer

    // ─────────── Stars ───────────
    const starConfigs = [
      { count: 5000, size: 0.8, colors: [0xffffff, 0xfff4e6, 0xe8f4f8] },
      { count: 5000, size: 0.5, colors: [0xffaa44, 0xff8822, 0xffcc66] },
      { count: 5000, size: 0.4, colors: [0x4488ff, 0x2266cc, 0x88aaff] },
    ]
    const weightedColors = (cfg: typeof starConfigs[0]) => {
      const arr: THREE.Color[] = []
      cfg.colors.forEach((c, i) => {
        const weight = i === 0 ? 7 : i === 1 ? 2 : 1
        for (let w = 0; w < weight; w++) arr.push(new THREE.Color(c))
      })
      return arr
    }

    starConfigs.forEach(cfg => {
      const geo = new THREE.BufferGeometry()
      const pos: number[] = []
      const col: number[] = []
      const palette = weightedColors(cfg)
      for (let i = 0; i < cfg.count; i++) {
        pos.push((Math.random() - 0.5) * 2000, (Math.random() - 0.5) * 2000, (Math.random() - 0.5) * 2000)
        const c = palette[Math.floor(Math.random() * palette.length)]
        col.push(c.r, c.g, c.b)
      }
      geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
      geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3))
      const mat = new THREE.PointsMaterial({ size: cfg.size, vertexColors: true, transparent: true, opacity: 0.8, sizeAttenuation: true })
      const pts = new THREE.Points(geo, mat)
      starsRef.current.push(pts)
      scene.add(pts)
    })

    // ─────────── Nebula ───────────
    const nebGeo = new THREE.BufferGeometry()
    const nebPos: number[] = []
    const nebCol: number[] = []
    const nebColors = [new THREE.Color(0x0033ff), new THREE.Color(0xff0066)]
    for (let i = 0; i < 3000; i++) {
      const r = Math.random() * 300 + 100
      const a = Math.random() * Math.PI * 2
      const b = Math.random() * Math.PI * 2
      nebPos.push(r * Math.sin(a) * Math.cos(b), r * Math.sin(a) * Math.sin(b), r * Math.cos(a))
      const c = nebColors[Math.floor(Math.random() * 2)]
      nebCol.push(c.r, c.g, c.b)
    }
    nebGeo.setAttribute('position', new THREE.Float32BufferAttribute(nebPos, 3))
    nebGeo.setAttribute('color', new THREE.Float32BufferAttribute(nebCol, 3))
    const nebMat = new THREE.PointsMaterial({ size: 2, vertexColors: true, transparent: true, opacity: 0.3, sizeAttenuation: true })
    const nebula = new THREE.Points(nebGeo, nebMat)
    nebulaRef.current = nebula
    scene.add(nebula)

    // ─────────── Mountains ───────────
    MOUNTAIN_LAYERS.forEach(layer => {
      const geo = new THREE.PlaneGeometry(600, layer.height, layer.segments, 1)
      const pos = geo.attributes['position'] as THREE.BufferAttribute
      for (let i = 0; i < pos.count; i++) {
        if (pos.getY(i) > 0) {
          const xFrac = (pos.getX(i) + 300) / 600
          const peak = Math.sin(xFrac * Math.PI * 3) * layer.height * 0.4
            + Math.sin(xFrac * Math.PI * 7) * layer.height * 0.2
            + Math.sin(xFrac * Math.PI * 13) * layer.height * 0.1
            + (Math.random() - 0.5) * layer.height * 0.15
          pos.setY(i, pos.getY(i) + peak)
        }
      }
      pos.needsUpdate = true
      geo.computeVertexNormals()

      const mat = new THREE.MeshBasicMaterial({
        color: layer.color,
        transparent: true,
        opacity: layer.opacity,
        side: THREE.FrontSide,
      })
      const mesh = new THREE.Mesh(geo, mat)
      mesh.position.z = layer.distance
      mesh.position.y = layer.distance
      mountainsRef.current.push(mesh)
      origZRef.current.push(layer.distance)
      scene.add(mesh)
    })

    // ─────────── GSAP entrance ───────────
    gsap.fromTo('.hz-side-menu', { x: -100, opacity: 0 }, { x: 0, opacity: 1, duration: 1.5, ease: 'power3.out', delay: 0.5 })
    gsap.fromTo('.hz-subtitle-line', { y: 50, opacity: 0 }, { y: 0, opacity: 1, duration: 1.2, stagger: 0.2, ease: 'power3.out', delay: 0.8 })
    gsap.fromTo('.hz-scroll-indicator', { y: 50, opacity: 0 }, { y: 0, opacity: 1, duration: 1.2, ease: 'power3.out', delay: 1.2 })
    gsap.fromTo('.hz-title-wrapper', { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 1.5, ease: 'power3.out', delay: 0.3 })

    // ─────────── Scroll handler ───────────
    const handleScroll = () => {
      const rect = container.getBoundingClientRect()
      const scrolled = -rect.top
      const total = container.scrollHeight - window.innerHeight
      const progress = Math.max(0, Math.min(1, scrolled / total))

      if (progressRef.current) progressRef.current.style.width = `${progress * 100}%`

      const idx = Math.min(Math.floor(progress * SECTIONS.length), SECTIONS.length - 1)
      if (idx !== sectionRef.current) {
        sectionRef.current = idx
        if (subtitleRef.current) {
          gsap.to(subtitleRef.current, { opacity: 0, y: -20, duration: 0.3, onComplete: () => {
            if (subtitleRef.current) {
              subtitleRef.current.textContent = SECTIONS[idx].subtitle
              gsap.to(subtitleRef.current, { opacity: 1, y: 0, duration: 0.5 })
            }
          }})
        }
        if (counterRef.current) counterRef.current.textContent = `0${idx + 1}`
      }

      const s = SECTIONS[idx]
      const localProg = (progress * SECTIONS.length) - idx
      let nextCam = s.cam
      if (idx < SECTIONS.length - 1) {
        const ns = SECTIONS[idx + 1]
        nextCam = {
          x: s.cam.x + (ns.cam.x - s.cam.x) * localProg,
          y: s.cam.y + (ns.cam.y - s.cam.y) * localProg,
          z: s.cam.z + (ns.cam.z - s.cam.z) * localProg,
        }
      }
      targetCamRef.current = nextCam

      // Mountain parallax + nebula follow
      const mountains = mountainsRef.current
      const orig = origZRef.current
      mountains.forEach((m, i) => {
        if (progress > 0.7) {
          m.position.z = orig[i] + (progress - 0.7) * 3 * 100 * (i + 1)
        } else {
          m.position.z = orig[i]
        }
      })
      const nebula = nebulaRef.current
      if (nebula && mountains[3]) nebula.position.z = mountains[3].position.z * 0.3
    }

    window.addEventListener('scroll', handleScroll, { passive: true })

    // ─────────── Animate loop ───────────
    let time = 0
    const animate = () => {
      animIdRef.current = requestAnimationFrame(animate)
      time += 0.01

      starsRef.current.forEach((s, i) => {
        s.rotation.y += 0.0001 * (i + 1)
        s.rotation.x += 0.00005 * (i + 1)
      })

      const nbMat = nebulaRef.current?.material as THREE.PointsMaterial | null
      if (nbMat) nbMat.opacity = 0.3 + Math.sin(time * 0.5) * 0.1

      // Mountain float + parallax
      mountainsRef.current.forEach((m, i) => {
        const pf = 1 + i * 0.5
        m.position.x = Math.sin(time * 0.1) * 2 * pf
        m.position.y = 50 + Math.cos(time * 0.15) * 1 * pf
      })

      // Camera smooth lerp — only if scroll has happened
      const cam = cameraRef.current
      if (cam && targetCamRef.current !== undefined) {
        const target = targetCamRef.current
        const sm = smoothCamRef.current
        sm.x += (target.x - sm.x) * 0.05
        sm.y += (target.y - sm.y) * 0.05
        sm.z += (target.z - sm.z) * 0.05
        cam.position.x = sm.x + Math.sin(time * 0.1) * 2
        cam.position.y = sm.y + Math.cos(time * 0.15) * 1
        cam.position.z = sm.z
      } else if (cam) {
        // subtle float when not scrolling
        cam.position.x = Math.sin(time * 0.1) * 2
        cam.position.y = 20 + Math.cos(time * 0.15) * 1
      }
      cam?.lookAt(0, 10, -600)

      composerRef.current?.render()
    }
    animate()

    // ─────────── Resize ───────────
    const handleResize = () => {
      if (!cameraRef.current || !rendererRef.current || !composerRef.current) return
      cameraRef.current.aspect = window.innerWidth / window.innerHeight
      cameraRef.current.updateProjectionMatrix()
      rendererRef.current.setSize(window.innerWidth, window.innerHeight)
      composerRef.current.setSize(window.innerWidth, window.innerHeight)
    }
    window.addEventListener('resize', handleResize)

    return () => {
      cancelAnimationFrame(animIdRef.current)
      window.removeEventListener('scroll', handleScroll)
      window.removeEventListener('resize', handleResize)
      composerRef.current?.dispose()
      rendererRef.current?.dispose()
      if (canvas.contains(renderer.domElement)) canvas.removeChild(renderer.domElement)
      sceneRef.current = null
      cameraRef.current = null
      rendererRef.current = null
      composerRef.current = null
      starsRef.current = []
      mountainsRef.current = []
      nebulaRef.current = null
    }
  }, [])

  return (
    <div ref={containerRef} className="hz-container">
      {/* Fixed canvas */}
      <div ref={canvasRef} className="hz-canvas" />

      {/* Sticky viewport */}
      <div ref={stickyRef} className="hz-sticky">

        {/* Side menu */}
        <nav className="hz-side-menu">
          <div className="hz-menu-icon">
            <span /><span /><span />
          </div>
          <div className="hz-vertical-text">CIBER SYSTEM</div>
        </nav>

        {/* Center content */}
        <div className="hz-content">
          {/* GooeyText headline */}
          <div className="hz-title-wrapper">
            <GooeyText
              texts={TITLES}
              morphTime={1.5}
              cooldownTime={0.5}
              textClassName="hz-title-text"
            />
          </div>

          {/* Subtitle */}
          <div className="hz-subtitle-wrapper">
            <span ref={subtitleRef} className="hz-subtitle-line">
              {SECTIONS[0].subtitle}
            </span>
          </div>

          {/* Scroll indicator */}
          <div className="hz-scroll-indicator">
            <div className="hz-scroll-text">SCROLL TO EXPLORE</div>
            <div className="hz-progress-track">
              <div ref={progressRef} className="hz-progress-fill" />
            </div>
            <span ref={counterRef} className="hz-section-counter">01</span>
          </div>
        </div>

        {/* Scan-line overlay */}
        <div className="hz-scanlines" />
      </div>
    </div>
  )
}
