import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { gsap } from 'gsap'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass'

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

// ─── Constants ────────────────────────────────────────────────────────────────

const TOTAL_SECTIONS = 2

const SECTION_TITLES: Record<number, string> = {
  0: 'HORIZON',
  1: 'COSMOS',
  2: 'INFINITY',
}

const SECTION_SUBTITLES: Record<number, { line1: string; line2: string }> = {
  0: {
    line1: 'Where vision meets reality,',
    line2: 'we shape the future of tomorrow',
  },
  1: {
    line1: 'Beyond the boundaries of imagination,',
    line2: 'lies the universe of possibilities',
  },
  2: {
    line1: 'In the space between thought and creation,',
    line2: 'we find the essence of true innovation',
  },
}

const CAMERA_POSITIONS = [
  { x: 0, y: 30, z: 300 },
  { x: 0, y: 40, z: -50 },
  { x: 0, y: 50, z: -700 },
]

// ─── Helpers ─────────────────────────────────────────────────────────────────

function splitTitle(text: string) {
  return text.split('').map((char, i) => (
    <span key={i} className="title-char">
      {char === ' ' ? '\u00A0' : char}
    </span>
  ))
}

// ─── Component ────────────────────────────────────────────────────────────────

export function HorizonHero() {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const titleRef = useRef<HTMLHeadingElement>(null)
  const subtitleRef = useRef<HTMLDivElement>(null)
  const scrollProgressRef = useRef<HTMLDivElement>(null)
  const menuRef = useRef<HTMLDivElement>(null)

  const smoothCameraPos = useRef({ x: 0, y: 30, z: 100 })

  const [scrollProgress, setScrollProgress] = useState(0)
  const [currentSection, setCurrentSection] = useState(0)
  const [isReady, setIsReady] = useState(false)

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

    // Scene
    refs.scene = new THREE.Scene()
    refs.scene.fog = new THREE.FogExp2(0x000000, 0.00025)

    // Camera
    refs.camera = new THREE.PerspectiveCamera(
      75,
      window.innerWidth / window.innerHeight,
      0.1,
      3000,
    )
    refs.camera.position.set(0, 20, 100)

    // Renderer
    refs.renderer = new THREE.WebGLRenderer({
      canvas: canvasRef.current,
      antialias: true,
      alpha: true,
    })
    refs.renderer.setSize(window.innerWidth, window.innerHeight)
    refs.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    refs.renderer.toneMapping = THREE.ACESFilmicToneMapping
    refs.renderer.toneMappingExposure = 0.5

    // Post-processing
    refs.composer = new EffectComposer(refs.renderer)
    refs.composer.addPass(new RenderPass(refs.scene, refs.camera))
    refs.composer.addPass(
      new UnrealBloomPass(
        new THREE.Vector2(window.innerWidth, window.innerHeight),
        0.8,
        0.4,
        0.85,
      ),
    )

    // ── Stars (3 layers) ──────────────────────────────────────────────────────
    const starCount = 5000
    for (let layer = 0; layer < 3; layer++) {
      const geometry = new THREE.BufferGeometry()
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

      geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3))
      geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3))
      geometry.setAttribute('size', new THREE.BufferAttribute(sizes, 1))

      const material = new THREE.ShaderMaterial({
        uniforms: {
          time: { value: 0 },
          depth: { value: layer },
        },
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
            float dist = length(gl_PointCoord - vec2(0.5));
            if (dist > 0.5) discard;
            float opacity = 1.0 - smoothstep(0.0, 0.5, dist);
            gl_FragColor = vec4(vColor, opacity);
          }
        `,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })

      const points = new THREE.Points(geometry, material)
      refs.scene.add(points)
      refs.stars.push(points)
    }

    // ── Nebula ────────────────────────────────────────────────────────────────
    const nebulaMaterial = new THREE.ShaderMaterial({
      uniforms: {
        time: { value: 0 },
        color1: { value: new THREE.Color(0x0033ff) },
        color2: { value: new THREE.Color(0xff0066) },
        opacity: { value: 0.3 },
      },
      vertexShader: `
        varying vec2 vUv;
        varying float vElevation;
        uniform float time;
        void main() {
          vUv = uv;
          vec3 pos = position;
          float elevation = sin(pos.x * 0.01 + time) * cos(pos.y * 0.01 + time) * 20.0;
          pos.z += elevation;
          vElevation = elevation;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 color1;
        uniform vec3 color2;
        uniform float opacity;
        uniform float time;
        varying vec2 vUv;
        varying float vElevation;
        void main() {
          float m = sin(vUv.x * 10.0 + time) * cos(vUv.y * 10.0 + time);
          vec3 col = mix(color1, color2, m * 0.5 + 0.5);
          float alpha = opacity * (1.0 - length(vUv - 0.5) * 2.0);
          alpha *= 1.0 + vElevation * 0.01;
          gl_FragColor = vec4(col, alpha);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false,
    })

    const nebula = new THREE.Mesh(
      new THREE.PlaneGeometry(8000, 4000, 100, 100),
      nebulaMaterial,
    )
    nebula.position.z = -1050
    refs.scene.add(nebula)
    refs.nebula = nebula

    // ── Mountains (4 parallax layers) ─────────────────────────────────────────
    const mountainLayers = [
      { distance: -50, height: 60, color: 0x1a1a2e, opacity: 1 },
      { distance: -100, height: 80, color: 0x16213e, opacity: 0.8 },
      { distance: -150, height: 100, color: 0x0f3460, opacity: 0.6 },
      { distance: -200, height: 120, color: 0x0a4668, opacity: 0.4 },
    ]

    mountainLayers.forEach((ml, index) => {
      const pts: THREE.Vector2[] = []
      for (let i = 0; i <= 50; i++) {
        const x = (i / 50 - 0.5) * 1000
        const y =
          Math.sin(i * 0.1) * ml.height +
          Math.sin(i * 0.05) * ml.height * 0.5 +
          Math.random() * ml.height * 0.2 -
          100
        pts.push(new THREE.Vector2(x, y))
      }
      pts.push(new THREE.Vector2(5000, -300))
      pts.push(new THREE.Vector2(-5000, -300))

      const mountain = new THREE.Mesh(
        new THREE.ShapeGeometry(new THREE.Shape(pts)),
        new THREE.MeshBasicMaterial({
          color: ml.color,
          transparent: true,
          opacity: ml.opacity,
          side: THREE.DoubleSide,
        }),
      )
      mountain.position.z = ml.distance
      mountain.position.y = ml.distance
      mountain.userData = { baseZ: ml.distance, index }
      refs.scene.add(mountain)
      refs.mountains.push(mountain)
    })

    // Store initial z positions for scroll reset
    refs.locations = refs.mountains.map(m => m.position.z)

    // ── Atmosphere ────────────────────────────────────────────────────────────
    const atmoMaterial = new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 } },
      vertexShader: `
        varying vec3 vNormal;
        void main() {
          vNormal = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        varying vec3 vNormal;
        uniform float time;
        void main() {
          float intensity = pow(0.7 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.0);
          vec3 atmosphere = vec3(0.3, 0.6, 1.0) * intensity;
          float pulse = sin(time * 2.0) * 0.1 + 0.9;
          atmosphere *= pulse;
          gl_FragColor = vec4(atmosphere, intensity * 0.25);
        }
      `,
      side: THREE.BackSide,
      blending: THREE.AdditiveBlending,
      transparent: true,
    })
    refs.scene.add(
      new THREE.Mesh(new THREE.SphereGeometry(600, 32, 32), atmoMaterial),
    )

    // ── Animate loop ──────────────────────────────────────────────────────────
    const animate = () => {
      refs.animationId = requestAnimationFrame(animate)
      const t = Date.now() * 0.001

      refs.stars.forEach(sf => {
        ;(sf.material as THREE.ShaderMaterial).uniforms.time.value = t
      })

      if (refs.nebula) {
        ;(refs.nebula.material as THREE.ShaderMaterial).uniforms.time.value =
          t * 0.5
      }

      atmoMaterial.uniforms.time.value = t

      if (refs.camera) {
        const s = smoothCameraPos.current
        const factor = 0.05
        s.x += (refs.targetCameraX - s.x) * factor
        s.y += (refs.targetCameraY - s.y) * factor
        s.z += (refs.targetCameraZ - s.z) * factor

        refs.camera.position.x = s.x + Math.sin(t * 0.1) * 2
        refs.camera.position.y = s.y + Math.cos(t * 0.15) * 1
        refs.camera.position.z = s.z
        refs.camera.lookAt(0, 10, -600)
      }

      refs.mountains.forEach((mountain, i) => {
        const pf = 1 + i * 0.5
        mountain.position.x = Math.sin(t * 0.1) * 2 * pf
        mountain.position.y = 50 + Math.cos(t * 0.15) * 1 * pf
      })

      refs.composer?.render()
    }
    animate()

    setIsReady(true)

    // ── Resize ────────────────────────────────────────────────────────────────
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
      atmoMaterial.dispose()
      refs.renderer?.dispose()
      refs.stars = []
      refs.mountains = []
      refs.nebula = null
    }
  }, [])

  // ── GSAP entrance animations ────────────────────────────────────────────────
  useEffect(() => {
    if (!isReady) return

    gsap.set(
      [
        menuRef.current,
        titleRef.current,
        subtitleRef.current,
        scrollProgressRef.current,
      ],
      { visibility: 'visible' },
    )

    const tl = gsap.timeline()

    if (menuRef.current) {
      tl.from(menuRef.current, {
        x: -100,
        opacity: 0,
        duration: 1,
        ease: 'power3.out',
      })
    }

    if (titleRef.current) {
      const chars = titleRef.current.querySelectorAll('.title-char')
      tl.from(
        chars,
        { y: 200, opacity: 0, duration: 1.5, stagger: 0.05, ease: 'power4.out' },
        '-=0.5',
      )
    }

    if (subtitleRef.current) {
      const lines = subtitleRef.current.querySelectorAll('.subtitle-line')
      tl.from(
        lines,
        { y: 50, opacity: 0, duration: 1, stagger: 0.2, ease: 'power3.out' },
        '-=0.8',
      )
    }

    if (scrollProgressRef.current) {
      tl.from(
        scrollProgressRef.current,
        { opacity: 0, y: 50, duration: 1, ease: 'power2.out' },
        '-=0.5',
      )
    }

    return () => {
      tl.kill()
    }
  }, [isReady])

  // ── Scroll handling ─────────────────────────────────────────────────────────
  useEffect(() => {
    const handleScroll = () => {
      const scrollY = window.scrollY
      const maxScroll =
        document.documentElement.scrollHeight - window.innerHeight
      const progress = maxScroll > 0 ? Math.min(scrollY / maxScroll, 1) : 0

      setScrollProgress(progress)
      const newSection = Math.min(
        Math.floor(progress * TOTAL_SECTIONS),
        TOTAL_SECTIONS - 1,
      )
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
      <div
        ref={menuRef}
        className="horizon-side-menu"
        style={{ visibility: 'hidden' }}
      >
        <div className="horizon-menu-icon">
          <span />
          <span />
          <span />
        </div>
        <div className="horizon-vertical-text">SPACE</div>
      </div>

      {/* First-section fixed overlay */}
      <div className="horizon-hero-content">
        <h1
          ref={titleRef}
          className="horizon-title"
          style={{ visibility: 'hidden' }}
        >
          {splitTitle(SECTION_TITLES[0])}
        </h1>
        <div
          ref={subtitleRef}
          className="horizon-subtitle"
          style={{ visibility: 'hidden' }}
        >
          <p className="subtitle-line">{SECTION_SUBTITLES[0].line1}</p>
          <p className="subtitle-line">{SECTION_SUBTITLES[0].line2}</p>
        </div>
      </div>

      {/* Scroll progress indicator */}
      <div
        ref={scrollProgressRef}
        className="horizon-scroll-progress"
        style={{ visibility: 'hidden' }}
      >
        <div className="horizon-scroll-text">SCROLL</div>
        <div className="horizon-progress-track">
          <div
            className="horizon-progress-fill"
            style={{ width: `${scrollProgress * 100}%` }}
          />
        </div>
        <div className="horizon-section-counter">
          {String(currentSection + 1).padStart(2, '0')} /{' '}
          {String(TOTAL_SECTIONS).padStart(2, '0')}
        </div>
      </div>

      {/* Scrollable sections — create scroll height & reveal content */}
      <div className="horizon-scroll-sections">
        {[...Array(TOTAL_SECTIONS)].map((_, i) => (
          <section key={i} className="horizon-content-section">
            <h1 className="horizon-title">{splitTitle(SECTION_TITLES[i + 1] ?? '')}</h1>
            <div className="horizon-subtitle">
              <p className="subtitle-line">{SECTION_SUBTITLES[i + 1]?.line1}</p>
              <p className="subtitle-line">{SECTION_SUBTITLES[i + 1]?.line2}</p>
            </div>
          </section>
        ))}
      </div>
    </div>
  )
}
