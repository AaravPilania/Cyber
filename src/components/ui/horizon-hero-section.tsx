import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass'
import { GooeyText } from './gooey-text-morphing'

const TITLES = ['HORIZON', 'COSMOS', 'INFINITY']

const SECTIONS = [
  {
    title: 'HORIZON',
    sub1: 'Where vision meets reality,',
    sub2: 'we shape the future of tomorrow',
    cam: { x: 0, y: 30, z: 300 },
  },
  {
    title: 'COSMOS',
    sub1: 'Beyond the boundaries of imagination,',
    sub2: 'lies the universe of possibilities',
    cam: { x: 0, y: 40, z: -50 },
  },
  {
    title: 'INFINITY',
    sub1: 'In the space between thought and creation,',
    sub2: 'we find the essence of true innovation',
    cam: { x: 0, y: 50, z: -700 },
  },
]

export function HorizonHeroSection() {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef    = useRef<HTMLCanvasElement>(null)

  const smoothCamRef = useRef({ ...SECTIONS[0].cam })
  const targetCamRef = useRef({ ...SECTIONS[0].cam })
  const starsRef     = useRef<THREE.Points[]>([])
  const mountainsRef = useRef<THREE.Mesh[]>([])
  const origZRef     = useRef<number[]>([])
  const nebulaRef    = useRef<THREE.Mesh | null>(null)
  const animIdRef    = useRef<number | null>(null)

  const [scrollProgress, setScrollProgress] = useState(0)
  const [sectionIdx, setSectionIdx]         = useState(0)

  // ── Three.js ──────────────────────────────────────────────────────────────
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const W = window.innerWidth
    const H = window.innerHeight

    const scene = new THREE.Scene()
    scene.fog = new THREE.FogExp2(0x000000, 0.00025)

    const camera = new THREE.PerspectiveCamera(75, W / H, 0.1, 2000)
    camera.position.set(0, 30, 300)

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true })
    renderer.setSize(W, H)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.2

    const composer = new EffectComposer(renderer)
    composer.addPass(new RenderPass(scene, camera))
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 1.2, 0.5, 0.55))

    // ── Stars (3 layers) ───────────────────────────────────────────────────
    for (let layer = 0; layer < 3; layer++) {
      const N   = 5000
      const pos = new Float32Array(N * 3)
      const col = new Float32Array(N * 3)
      const sz  = new Float32Array(N)

      for (let j = 0; j < N; j++) {
        const r = 200 + Math.random() * 800
        const t = Math.random() * Math.PI * 2
        const p = Math.acos(Math.random() * 2 - 1)
        pos[j * 3]     = r * Math.sin(p) * Math.cos(t)
        pos[j * 3 + 1] = r * Math.sin(p) * Math.sin(t)
        pos[j * 3 + 2] = r * Math.cos(p)

        const c    = new THREE.Color()
        const pick = Math.random()
        if      (pick < 0.7) c.setHSL(0, 0, 0.8 + Math.random() * 0.2)
        else if (pick < 0.9) c.setHSL(0.08, 0.5, 0.8)
        else                 c.setHSL(0.6,  0.5, 0.8)
        col[j * 3] = c.r; col[j * 3 + 1] = c.g; col[j * 3 + 2] = c.b
        sz[j] = Math.random() * 2 + 0.5
      }

      const geo = new THREE.BufferGeometry()
      geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
      geo.setAttribute('color',    new THREE.BufferAttribute(col, 3))
      geo.setAttribute('size',     new THREE.BufferAttribute(sz,  1))

      const mat = new THREE.ShaderMaterial({
        uniforms: { time: { value: 0 }, depth: { value: layer } },
        vertexShader: `
          attribute float size; attribute vec3 color; varying vec3 vColor;
          uniform float time; uniform float depth;
          void main() {
            vColor = color;
            vec3 p = position;
            float a = time * 0.05 * (1.0 - depth * 0.3);
            mat2 rot = mat2(cos(a), -sin(a), sin(a), cos(a));
            p.xy = rot * p.xy;
            vec4 mv = modelViewMatrix * vec4(p, 1.0);
            gl_PointSize = size * (300.0 / -mv.z);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vColor;
          void main() {
            float d = length(gl_PointCoord - 0.5);
            if (d > 0.5) discard;
            gl_FragColor = vec4(vColor, 1.0 - smoothstep(0.0, 0.5, d));
          }
        `,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        vertexColors: true,
      })
      const pts = new THREE.Points(geo, mat)
      scene.add(pts)
      starsRef.current.push(pts)
    }

    // ── Nebula ─────────────────────────────────────────────────────────────
    const nebMat = new THREE.ShaderMaterial({
      uniforms: {
        time:    { value: 0 },
        color1:  { value: new THREE.Color(0x0033ff) },
        color2:  { value: new THREE.Color(0xff0066) },
        opacity: { value: 0.3 },
      },
      vertexShader: `
        varying vec2 vUv; varying float vElev; uniform float time;
        void main() {
          vUv = uv;
          vec3 p = position;
          vElev = sin(p.x * 0.01 + time) * cos(p.y * 0.01 + time) * 20.0;
          p.z += vElev;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
        }
      `,
      fragmentShader: `
        uniform vec3 color1; uniform vec3 color2; uniform float opacity; uniform float time;
        varying vec2 vUv; varying float vElev;
        void main() {
          float m = sin(vUv.x * 10.0 + time) * cos(vUv.y * 10.0 + time);
          vec3 col = mix(color1, color2, m * 0.5 + 0.5);
          float alpha = opacity * (1.0 - length(vUv - 0.5) * 2.0) * (1.0 + vElev * 0.01);
          gl_FragColor = vec4(col, alpha);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false,
    })
    const nebula = new THREE.Mesh(new THREE.PlaneGeometry(8000, 4000, 100, 100), nebMat)
    nebula.position.z = -1050
    scene.add(nebula)
    nebulaRef.current = nebula

    // ── Mountain silhouettes ───────────────────────────────────────────────
    const mDefs = [
      { z: -50,  h: 60,  color: 0x1a1a2e },
      { z: -100, h: 80,  color: 0x16213e },
      { z: -150, h: 100, color: 0x0f3460 },
      { z: -200, h: 120, color: 0x0a4668 },
    ]
    mDefs.forEach((def) => {
      const pts: THREE.Vector2[] = []
      for (let i = 0; i <= 50; i++) {
        const x = (i / 50 - 0.5) * 1000
        const y = Math.sin(i * 0.1) * def.h + Math.sin(i * 0.05) * def.h * 0.5 - 100
        pts.push(new THREE.Vector2(x, y))
      }
      pts.push(new THREE.Vector2(5000, -300))
      pts.push(new THREE.Vector2(-5000, -300))

      const geo  = new THREE.ShapeGeometry(new THREE.Shape(pts))
      const mat  = new THREE.MeshBasicMaterial({ color: def.color, side: THREE.DoubleSide })
      const mesh = new THREE.Mesh(geo, mat)
      mesh.position.set(0, def.z, def.z)
      scene.add(mesh)
      mountainsRef.current.push(mesh)
      origZRef.current.push(def.z)
    })

    // ── Atmosphere glow ────────────────────────────────────────────────────
    const atmMat = new THREE.ShaderMaterial({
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
    const atm = new THREE.Mesh(new THREE.SphereGeometry(600, 32, 32), atmMat)
    scene.add(atm)

    // ── Render loop ────────────────────────────────────────────────────────
    const loop = () => {
      animIdRef.current = requestAnimationFrame(loop)
      const t = Date.now() * 0.001

      starsRef.current.forEach(s => {
        ;(s.material as THREE.ShaderMaterial).uniforms.time.value = t
      })
      nebMat.uniforms.time.value = t * 0.5
      atmMat.uniforms.time.value = t

      const tgt = targetCamRef.current
      const sm  = smoothCamRef.current
      sm.x += (tgt.x - sm.x) * 0.05
      sm.y += (tgt.y - sm.y) * 0.05
      sm.z += (tgt.z - sm.z) * 0.05

      camera.position.x = sm.x + Math.sin(t * 0.1) * 2
      camera.position.y = sm.y + Math.cos(t * 0.15) * 1
      camera.position.z = sm.z
      camera.lookAt(0, 10, -600)

      mountainsRef.current.forEach((m, i) => {
        m.position.x = Math.sin(t * 0.1) * 2 * (1 + i * 0.5)
      })

      composer.render()
    }
    loop()

    // ── Resize ─────────────────────────────────────────────────────────────
    const onResize = () => {
      camera.aspect = window.innerWidth / window.innerHeight
      camera.updateProjectionMatrix()
      renderer.setSize(window.innerWidth, window.innerHeight)
      composer.setSize(window.innerWidth, window.innerHeight)
    }
    window.addEventListener('resize', onResize)

    return () => {
      if (animIdRef.current !== null) cancelAnimationFrame(animIdRef.current)
      window.removeEventListener('resize', onResize)
      starsRef.current.forEach(s => {
        s.geometry.dispose()
        ;(s.material as THREE.ShaderMaterial).dispose()
      })
      starsRef.current = []
      mountainsRef.current.forEach(m => {
        m.geometry.dispose()
        ;(m.material as THREE.MeshBasicMaterial).dispose()
      })
      mountainsRef.current = []
      nebula.geometry.dispose()
      nebMat.dispose()
      atm.geometry.dispose()
      atmMat.dispose()
      renderer.dispose()
    }
  }, [])

  // ── Scroll ─────────────────────────────────────────────────────────────────
  useEffect(() => {
    const onScroll = () => {
      const maxScroll = document.documentElement.scrollHeight - window.innerHeight
      if (maxScroll <= 0) return
      const progress = Math.max(0, Math.min(1, window.scrollY / maxScroll))
      const n        = SECTIONS.length
      const raw      = progress * n
      const idx      = Math.min(n - 1, Math.floor(raw))
      const frac     = raw % 1

      setScrollProgress(progress)
      setSectionIdx(idx)

      const curr = SECTIONS[idx].cam
      const next = SECTIONS[Math.min(idx + 1, n - 1)].cam
      targetCamRef.current = {
        x: curr.x + (next.x - curr.x) * frac,
        y: curr.y + (next.y - curr.y) * frac,
        z: curr.z + (next.z - curr.z) * frac,
      }

      mountainsRef.current.forEach((m, i) => {
        m.position.z = progress > 0.7 ? 600000 : origZRef.current[i]
      })
      if (nebulaRef.current) {
        nebulaRef.current.position.z = progress > 0.7 ? 600000 : (origZRef.current[3] ?? -1050)
      }
    }

    window.addEventListener('scroll', onScroll, { passive: true })
    onScroll()
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  const sec = SECTIONS[sectionIdx]

  return (
    <div ref={containerRef} className="hz-container">
      <canvas ref={canvasRef} className="hz-canvas" />

      {/* CRT scanlines */}
      <div className="hz-scanlines" />

      <div className="hz-sticky">
        {/* Side menu */}
        <div className="hz-side-menu">
          <div className="hz-menu-icon">
            <span /><span /><span />
          </div>
          <div className="hz-vertical-text">SPACE</div>
        </div>

        {/* Centre content */}
        <div className="hz-center">
          <div className="hz-title-wrapper">
            <GooeyText
              texts={TITLES}
              morphTime={1.2}
              cooldownTime={2.5}
              className="w-full h-full"
              textStyle={{
                fontFamily: "'Chakra Petch', sans-serif",
                fontSize: 'clamp(3.5rem, 11vw, 10rem)',
                fontWeight: '700',
                letterSpacing: '0.12em',
                color: '#ffffff',
              }}
            />
          </div>

          <div key={sectionIdx} className="hz-subtitle">
            <p className="hz-sub-line">{sec.sub1}</p>
            <p className="hz-sub-line">{sec.sub2}</p>
          </div>
        </div>

        {/* Scroll progress bar */}
        <div className="hz-scroll-bar">
          <span className="hz-scroll-label">SCROLL</span>
          <div className="hz-progress-track">
            <div className="hz-progress-fill" style={{ width: `${scrollProgress * 100}%` }} />
          </div>
          <span className="hz-section-counter">
            {String(sectionIdx + 1).padStart(2, '0')} / {String(SECTIONS.length).padStart(2, '0')}
          </span>
        </div>
      </div>
    </div>
  )
}
