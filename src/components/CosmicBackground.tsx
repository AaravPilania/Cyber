import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer'
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass'
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass'

interface Refs {
  scene: THREE.Scene | null
  camera: THREE.PerspectiveCamera | null
  renderer: THREE.WebGLRenderer | null
  composer: EffectComposer | null
  stars: THREE.Points[]
  nebula: THREE.Mesh | null
  animationId: number | null
}

export default function CosmicBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const refs = useRef<Refs>({
    scene: null, camera: null, renderer: null,
    composer: null, stars: [], nebula: null, animationId: null
  })

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const r = refs.current

    // Scene
    r.scene = new THREE.Scene()
    r.scene.fog = new THREE.FogExp2(0x000000, 0.00015)

    // Camera
    r.camera = new THREE.PerspectiveCamera(72, window.innerWidth / window.innerHeight, 0.1, 2000)
    r.camera.position.set(0, 18, 100)
    r.camera.lookAt(0, 8, -600)

    // Renderer
    r.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true })
    r.renderer.setSize(window.innerWidth, window.innerHeight)
    r.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    r.renderer.toneMapping = THREE.ACESFilmicToneMapping
    r.renderer.toneMappingExposure = 0.35

    // Post-processing: bloom makes stars glow
    r.composer = new EffectComposer(r.renderer)
    r.composer.addPass(new RenderPass(r.scene, r.camera))
    r.composer.addPass(new UnrealBloomPass(
      new THREE.Vector2(window.innerWidth, window.innerHeight),
      0.55, 0.35, 0.88
    ))

    // Three layers of stars with different rotation speeds
    for (let layer = 0; layer < 3; layer++) {
      const count = 4500
      const positions = new Float32Array(count * 3)
      const colors = new Float32Array(count * 3)
      const sizes = new Float32Array(count)

      for (let j = 0; j < count; j++) {
        const radius = 200 + Math.random() * 900
        const theta = Math.random() * Math.PI * 2
        const phi = Math.acos(Math.random() * 2 - 1)
        positions[j * 3]     = radius * Math.sin(phi) * Math.cos(theta)
        positions[j * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta)
        positions[j * 3 + 2] = radius * Math.cos(phi)

        const c = new THREE.Color()
        const roll = Math.random()
        if (roll < 0.68)      c.setHSL(0, 0, 0.7 + Math.random() * 0.3)        // white/grey
        else if (roll < 0.86) c.setHSL(0.08, 0.5, 0.82)                         // warm gold
        else                  c.setHSL(0.58, 0.5, 0.85)                          // cold blue

        colors[j * 3] = c.r; colors[j * 3 + 1] = c.g; colors[j * 3 + 2] = c.b
        sizes[j] = Math.random() * 2.2 + 0.4
      }

      const geo = new THREE.BufferGeometry()
      geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
      geo.setAttribute('color',    new THREE.BufferAttribute(colors, 3))
      geo.setAttribute('size',     new THREE.BufferAttribute(sizes, 1))

      const mat = new THREE.ShaderMaterial({
        uniforms: {
          time:  { value: 0 },
          depth: { value: layer }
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
            float spd = 0.035 * (1.0 - depth * 0.28);
            float a = time * spd;
            mat2 rot = mat2(cos(a), -sin(a), sin(a), cos(a));
            pos.xy = rot * pos.xy;
            vec4 mv = modelViewMatrix * vec4(pos, 1.0);
            gl_PointSize = size * (260.0 / -mv.z);
            gl_Position = projectionMatrix * mv;
          }
        `,
        fragmentShader: `
          varying vec3 vColor;
          void main() {
            float dist = length(gl_PointCoord - vec2(0.5));
            if (dist > 0.5) discard;
            float alpha = 1.0 - smoothstep(0.0, 0.5, dist);
            gl_FragColor = vec4(vColor, alpha);
          }
        `,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        vertexColors: true
      })

      const points = new THREE.Points(geo, mat)
      r.scene.add(points)
      r.stars.push(points)
    }

    // Nebula — deep space glow (very subtle, dark blue-purple)
    const nebMat = new THREE.ShaderMaterial({
      uniforms: {
        time:    { value: 0 },
        color1:  { value: new THREE.Color(0x000d22) },
        color2:  { value: new THREE.Color(0x1a0022) },
        opacity: { value: 0.18 }
      },
      vertexShader: `
        varying vec2 vUv;
        varying float vElevation;
        uniform float time;
        void main() {
          vUv = uv;
          vec3 pos = position;
          float elev = sin(pos.x * 0.008 + time) * cos(pos.y * 0.008 + time) * 18.0;
          pos.z += elev;
          vElevation = elev;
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
          float m = sin(vUv.x * 7.0 + time * 0.5) * cos(vUv.y * 7.0 + time * 0.4);
          vec3 col = mix(color1, color2, m * 0.5 + 0.5);
          float alpha = opacity * (1.0 - length(vUv - 0.5) * 2.0);
          alpha *= 1.0 + vElevation * 0.006;
          gl_FragColor = vec4(col, max(0.0, alpha));
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      side: THREE.DoubleSide,
      depthWrite: false
    })
    r.nebula = new THREE.Mesh(new THREE.PlaneGeometry(8000, 4000, 60, 60), nebMat)
    r.nebula.position.z = -700
    r.scene.add(r.nebula)

    // Atmosphere rim glow (cold blue)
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
        varying vec3 vNormal;
        uniform float time;
        void main() {
          float intensity = pow(0.68 - dot(vNormal, vec3(0.0, 0.0, 1.0)), 2.2);
          vec3 atm = vec3(0.08, 0.22, 0.75) * intensity;
          float pulse = sin(time * 1.2) * 0.06 + 0.94;
          atm *= pulse;
          gl_FragColor = vec4(atm, intensity * 0.16);
        }
      `,
      side: THREE.BackSide,
      blending: THREE.AdditiveBlending,
      transparent: true
    })
    r.scene.add(new THREE.Mesh(new THREE.SphereGeometry(480, 32, 32), atmMat))

    // Animation
    const animate = () => {
      r.animationId = requestAnimationFrame(animate)
      const t = Date.now() * 0.001

      r.stars.forEach(s => {
        (s.material as THREE.ShaderMaterial).uniforms.time.value = t
      })
      if (r.nebula) {
        (r.nebula.material as THREE.ShaderMaterial).uniforms.time.value = t * 0.35
      }

      // Subtle camera float — doesn't compete with content
      if (r.camera) {
        r.camera.position.x = Math.sin(t * 0.07) * 2.5
        r.camera.position.y = 18 + Math.cos(t * 0.11) * 1.2
        r.camera.lookAt(0, 8, -600)
      }

      r.composer?.render()
    }
    animate()

    const onResize = () => {
      if (!r.camera || !r.renderer || !r.composer) return
      r.camera.aspect = window.innerWidth / window.innerHeight
      r.camera.updateProjectionMatrix()
      r.renderer.setSize(window.innerWidth, window.innerHeight)
      r.composer.setSize(window.innerWidth, window.innerHeight)
    }
    window.addEventListener('resize', onResize)

    return () => {
      window.removeEventListener('resize', onResize)
      if (r.animationId != null) cancelAnimationFrame(r.animationId)
      r.stars.forEach(s => {
        s.geometry.dispose()
        ;(s.material as THREE.Material).dispose()
      })
      if (r.nebula) {
        r.nebula.geometry.dispose()
        ;(r.nebula.material as THREE.Material).dispose()
      }
      r.renderer?.dispose()
      r.stars = []
      r.nebula = null
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', zIndex: 0 }}
    />
  )
}
