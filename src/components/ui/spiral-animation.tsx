import { useEffect, useRef, useState } from 'react'
import { gsap } from 'gsap'

class Vector2D {
  x: number
  y: number
  constructor(x: number, y: number) { this.x = x; this.y = y }
  static random(min: number, max: number): number {
    return min + Math.random() * (max - min)
  }
}

class Vector3D {
  x: number
  y: number
  z: number
  constructor(x: number, y: number, z: number) { this.x = x; this.y = y; this.z = z }
}

class AnimationController {
  private timeline: gsap.core.Timeline
  private time = 0
  private ctx: CanvasRenderingContext2D
  private stars: Star[] = []
  private readonly size: number

  private readonly changeEventTime = 0.32
  public readonly cameraZ = -400
  private readonly cameraTravelDistance = 3400
  private readonly startDotYOffset = 28
  public readonly viewZoom = 100
  private readonly numberOfStars = 5000
  private readonly trailLength = 80

  constructor(ctx: CanvasRenderingContext2D, size: number) {
    this.ctx = ctx
    this.size = size
    this.timeline = gsap.timeline({ repeat: -1 })
    this.setupSeededStars()
    this.setupTimeline()
  }

  private setupSeededStars() {
    const originalRandom = Math.random
    let seed = 1234
    Math.random = () => {
      seed = (seed * 9301 + 49297) % 233280
      return seed / 233280
    }
    for (let i = 0; i < this.numberOfStars; i++) {
      this.stars.push(new Star(this.cameraZ, this.cameraTravelDistance))
    }
    Math.random = originalRandom
  }

  private setupTimeline() {
    this.timeline.to(this, {
      time: 1,
      duration: 15,
      repeat: -1,
      ease: 'none',
      onUpdate: () => this.render()
    })
  }

  public ease(p: number, g: number): number {
    if (p < 0.5) return 0.5 * Math.pow(2 * p, g)
    return 1 - 0.5 * Math.pow(2 * (1 - p), g)
  }

  public easeOutElastic(x: number): number {
    const c4 = (2 * Math.PI) / 4.5
    if (x <= 0) return 0
    if (x >= 1) return 1
    return Math.pow(2, -8 * x) * Math.sin((x * 8 - 0.75) * c4) + 1
  }

  public map(value: number, start1: number, stop1: number, start2: number, stop2: number): number {
    return start2 + (stop2 - start2) * ((value - start1) / (stop1 - start1))
  }

  public constrain(value: number, min: number, max: number): number {
    return Math.min(Math.max(value, min), max)
  }

  public lerp(start: number, end: number, t: number): number {
    return start * (1 - t) + end * t
  }

  public spiralPath(p: number): Vector2D {
    p = this.constrain(1.2 * p, 0, 1)
    p = this.ease(p, 1.8)
    const turns = 6
    const theta = 2 * Math.PI * turns * Math.sqrt(p)
    const r = 170 * Math.sqrt(p)
    return new Vector2D(r * Math.cos(theta), r * Math.sin(theta) + this.startDotYOffset)
  }

  public rotate(v1: Vector2D, v2: Vector2D, p: number, orientation: boolean): Vector2D {
    const middle = new Vector2D((v1.x + v2.x) / 2, (v1.y + v2.y) / 2)
    const dx = v1.x - middle.x
    const dy = v1.y - middle.y
    const angle = Math.atan2(dy, dx)
    const o = orientation ? -1 : 1
    const rr = Math.sqrt(dx * dx + dy * dy)
    const bounce = Math.sin(p * Math.PI) * 0.05 * (1 - p)
    return new Vector2D(
      middle.x + rr * (1 + bounce) * Math.cos(angle + o * Math.PI * this.easeOutElastic(p)),
      middle.y + rr * (1 + bounce) * Math.sin(angle + o * Math.PI * this.easeOutElastic(p))
    )
  }

  public showProjectedDot(position: Vector3D, sizeFactor: number) {
    const t2 = this.constrain(this.map(this.time, this.changeEventTime, 1, 0, 1), 0, 1)
    const newCameraZ = this.cameraZ + this.ease(Math.pow(t2, 1.2), 1.8) * this.cameraTravelDistance
    if (position.z > newCameraZ) {
      const depth = position.z - newCameraZ
      const x = this.viewZoom * position.x / depth
      const y = this.viewZoom * position.y / depth
      const sw = 400 * sizeFactor / depth
      this.ctx.lineWidth = sw
      this.ctx.beginPath()
      this.ctx.arc(x, y, 0.5, 0, Math.PI * 2)
      this.ctx.fill()
    }
  }

  private drawStartDot() {
    if (this.time > this.changeEventTime) {
      const dy = this.cameraZ * this.startDotYOffset / this.viewZoom
      this.showProjectedDot(new Vector3D(0, dy, this.cameraTravelDistance), 2.5)
    }
  }

  public render() {
    const ctx = this.ctx
    if (!ctx) return
    ctx.fillStyle = 'black'
    ctx.fillRect(0, 0, this.size, this.size)
    ctx.save()
    ctx.translate(this.size / 2, this.size / 2)

    const t1 = this.constrain(this.map(this.time, 0, this.changeEventTime + 0.25, 0, 1), 0, 1)
    const t2 = this.constrain(this.map(this.time, this.changeEventTime, 1, 0, 1), 0, 1)

    ctx.rotate(-Math.PI * this.ease(t2, 2.7))

    for (let i = 0; i < this.trailLength; i++) {
      const f = this.map(i, 0, this.trailLength, 1.1, 0.1)
      const sw = (1.3 * (1 - t1) + 3.0 * Math.sin(Math.PI * t1)) * f
      ctx.fillStyle = 'white'
      ctx.lineWidth = sw
      const pathTime = t1 - 0.00015 * i
      const pos = this.spiralPath(pathTime)
      const offset = new Vector2D(pos.x + 5, pos.y + 5)
      const rotated = this.rotate(pos, offset, Math.sin(this.time * Math.PI * 2) * 0.5 + 0.5, i % 2 === 0)
      ctx.beginPath()
      ctx.arc(rotated.x, rotated.y, sw / 2, 0, Math.PI * 2)
      ctx.fill()
    }

    ctx.fillStyle = 'white'
    for (const star of this.stars) {
      star.render(t1, this)
    }

    this.drawStartDot()
    ctx.restore()
  }

  public pause() { this.timeline.pause() }
  public resume() { this.timeline.play() }
  public destroy() { this.timeline.kill() }
}

class Star {
  private dx: number
  private dy: number
  private spiralLocation: number
  private strokeWeightFactor: number
  private z: number
  private angle: number
  private distance: number
  private rotationDirection: number
  private expansionRate: number
  private finalScale: number

  constructor(cameraZ: number, cameraTravelDistance: number) {
    this.angle = Math.random() * Math.PI * 2
    this.distance = 30 * Math.random() + 15
    this.rotationDirection = Math.random() > 0.5 ? 1 : -1
    this.expansionRate = 1.2 + Math.random() * 0.8
    this.finalScale = 0.7 + Math.random() * 0.6
    this.dx = this.distance * Math.cos(this.angle)
    this.dy = this.distance * Math.sin(this.angle)
    this.spiralLocation = (1 - Math.pow(1 - Math.random(), 3.0)) / 1.3
    this.z = Vector2D.random(0.5 * cameraZ, cameraTravelDistance + cameraZ)
    const lerp = (s: number, e: number, t: number) => s * (1 - t) + e * t
    this.z = lerp(this.z, cameraTravelDistance / 2, 0.3 * this.spiralLocation)
    this.strokeWeightFactor = Math.pow(Math.random(), 2.0)
  }

  render(p: number, c: AnimationController) {
    const spiralPos = c.spiralPath(this.spiralLocation)
    const q = p - this.spiralLocation
    if (q <= 0) return

    const dp = c.constrain(4 * q, 0, 1)
    const elastic = c.easeOutElastic(dp)
    const power = Math.pow(dp, 2)

    let easing: number
    if (dp < 0.3) easing = c.lerp(dp, power, dp / 0.3)
    else if (dp < 0.7) easing = c.lerp(power, elastic, (dp - 0.3) / 0.4)
    else easing = elastic

    let screenX: number, screenY: number

    if (dp < 0.3) {
      const t = easing / 0.3
      screenX = c.lerp(spiralPos.x, spiralPos.x + this.dx * 0.3, t)
      screenY = c.lerp(spiralPos.y, spiralPos.y + this.dy * 0.3, t)
    } else if (dp < 0.7) {
      const mid = (dp - 0.3) / 0.4
      const curve = Math.sin(mid * Math.PI) * this.rotationDirection * 1.5
      const bx = spiralPos.x + this.dx * 0.3, by = spiralPos.y + this.dy * 0.3
      const tx = spiralPos.x + this.dx * 0.7, ty = spiralPos.y + this.dy * 0.7
      const px = -this.dy * 0.4 * curve, py = this.dx * 0.4 * curve
      screenX = c.lerp(bx, tx, mid) + px * mid
      screenY = c.lerp(by, ty, mid) + py * mid
    } else {
      const fin = (dp - 0.7) / 0.3
      const bx = spiralPos.x + this.dx * 0.7, by = spiralPos.y + this.dy * 0.7
      const tDist = this.distance * this.expansionRate * 1.5
      const sAngle = this.angle + 1.2 * this.rotationDirection * fin * Math.PI
      const tx = spiralPos.x + tDist * Math.cos(sAngle)
      const ty = spiralPos.y + tDist * Math.sin(sAngle)
      screenX = c.lerp(bx, tx, fin)
      screenY = c.lerp(by, ty, fin)
    }

    const vx = (this.z - c.cameraZ) * screenX / c.viewZoom
    const vy = (this.z - c.cameraZ) * screenY / c.viewZoom

    let sizeM = 1.0
    if (dp < 0.6) sizeM = 1.0 + dp * 0.2
    else { const t = (dp - 0.6) / 0.4; sizeM = 1.2 * (1 - t) + this.finalScale * t }

    c.showProjectedDot(new Vector3D(vx, vy, this.z), 8.5 * this.strokeWeightFactor * sizeM)
  }
}

export function SpiralAnimation() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animRef = useRef<AnimationController | null>(null)
  const [dims, setDims] = useState({ w: window.innerWidth, h: window.innerHeight })

  useEffect(() => {
    const onResize = () => setDims({ w: window.innerWidth, h: window.innerHeight })
    onResize()
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const dpr = window.devicePixelRatio || 1
    const size = Math.max(dims.w, dims.h)
    canvas.width = size * dpr
    canvas.height = size * dpr
    canvas.style.width = `${dims.w}px`
    canvas.style.height = `${dims.h}px`
    ctx.scale(dpr, dpr)

    animRef.current = new AnimationController(ctx, size)
    return () => {
      animRef.current?.destroy()
      animRef.current = null
    }
  }, [dims])

  return (
    <div className="relative w-full h-full">
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" />
    </div>
  )
}
