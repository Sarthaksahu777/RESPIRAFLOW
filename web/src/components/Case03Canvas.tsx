import { Canvas, useFrame } from '@react-three/fiber'
import { Html } from '@react-three/drei'
import { useEffect, useMemo, useRef } from 'react'
import { BufferAttribute, BufferGeometry, Color, DoubleSide } from 'three'
import { ContextFallback, Controls, type ViewCommand } from './AirwayCanvas'
import {
  portLabels, pressureColors, speedColors, type Case03Field, type Case03Geometry, type Case03Study,
  type Mode, type Port, type TrackPoint,
} from '../data/case03'

const ramps = { speed: speedColors.map(c => new Color(c)), pressure: pressureColors.map(c => new Color(c)) }
function fieldColor(value: number, range: [number, number], kind: keyof typeof ramps, target: Color) {
  const ramp = ramps[kind]
  const upper = ramp.length - 1
  const place = Math.max(0, Math.min(upper, upper * (value - range[0]) / (range[1] - range[0])))
  const index = Math.min(Math.floor(place), upper - 1)
  return target.copy(ramp[index]).lerp(ramp[index + 1], place - index)
}

function Surface({ anatomy, solid }: { anatomy: Case03Geometry; solid: boolean }) {
  const geometry = useMemo(() => {
    const mesh = new BufferGeometry()
    mesh.setIndex(anatomy.indices)
    mesh.setAttribute('position', new BufferAttribute(Float32Array.from(anatomy.positions), 3))
    mesh.computeVertexNormals()
    return mesh
  }, [anatomy])
  useEffect(() => () => geometry.dispose(), [geometry])
  return <mesh geometry={geometry} renderOrder={solid ? 0 : 2}>
    <meshStandardMaterial color={solid ? '#47dddf' : '#73b8c2'} roughness={.7} metalness={.12}
      transparent={!solid} opacity={solid ? 1 : .14} depthWrite={solid} side={DoubleSide} />
  </mesh>
}

function FieldCloud({ field, kind, range }: {
  field: Case03Field; kind: 'speed' | 'pressure'; range: [number, number]
}) {
  const geometry = useMemo(() => {
    const xyz = new Float32Array(field.samples.length * 3)
    const rgb = new Float32Array(xyz.length)
    const color = new Color()
    field.samples.forEach(([x, y, z, speed, pressure], index) => {
      xyz.set([x, y, z], index * 3)
      fieldColor(kind === 'speed' ? speed : pressure, range, kind, color).toArray(rgb, index * 3)
    })
    const buffer = new BufferGeometry()
    buffer.setAttribute('position', new BufferAttribute(xyz, 3))
    buffer.setAttribute('color', new BufferAttribute(rgb, 3))
    return buffer
  }, [field, kind, range])
  useEffect(() => () => geometry.dispose(), [geometry])
  return <points geometry={geometry}><pointsMaterial vertexColors size={.037} /></points>
}

function sampleTrack(track: TrackPoint[], time: number) {
  let low = 0
  let high = track.length - 1
  while (high - low > 1) {
    const middle = (high + low) >> 1
    if (track[middle][0] > time) high = middle
    else low = middle
  }
  const a = track[low]
  const b = track[high]
  const fraction = (time - a[0]) / (b[0] - a[0])
  return [1, 2, 3, 4].map(index => a[index] + fraction * (b[index] - a[index]))
}

function Particles({ field, range, playing, playbackRate }: {
  field: Case03Field; range: [number, number]; playing: boolean; playbackRate: number
}) {
  const clock = useRef(0)
  const color = useMemo(() => new Color(), [])
  const geometry = useMemo(() => {
    const buffer = new BufferGeometry()
    buffer.setAttribute('position', new BufferAttribute(Float32Array.from(field.tracks.flatMap(track => track[0].slice(1, 4))), 3))
    buffer.setAttribute('color', new BufferAttribute(Float32Array.from(field.tracks.flatMap(track =>
      fieldColor(track[0][4], range, 'speed', new Color()).toArray())), 3))
    return buffer
  }, [field, range])
  useEffect(() => () => geometry.dispose(), [geometry])
  useFrame((_, elapsed) => {
    if (!playing) return
    clock.current += Math.min(elapsed, .05) * playbackRate
    const position = geometry.getAttribute('position')
    const colors = geometry.getAttribute('color')
    field.tracks.forEach((track, index) => {
      const end = track[track.length - 1][0]
      const [x, y, z, speed] = sampleTrack(track, (clock.current + (index % 19) * .004) % end)
      position.setXYZ(index, x, y, z)
      fieldColor(speed, range, 'speed', color)
      colors.setXYZ(index, color.r, color.g, color.b)
    })
    position.needsUpdate = true
    colors.needsUpdate = true
  })
  return <points geometry={geometry} frustumCulled={false}>
    <pointsMaterial vertexColors size={.077} />
  </points>
}

function TrackLines({ field, range }: { field: Case03Field; range: [number, number] }) {
  const geometry = useMemo(() => {
    const xyz: number[] = []
    const rgb: number[] = []
    const color = new Color()
    for (const track of field.tracks) for (let step = 1; step < track.length; step++) {
      for (const [, x, y, z, speed] of [track[step - 1], track[step]]) {
        xyz.push(x, y, z)
        fieldColor(speed, range, 'speed', color)
        rgb.push(color.r, color.g, color.b)
      }
    }
    const buffer = new BufferGeometry()
    buffer.setAttribute('position', new BufferAttribute(Float32Array.from(xyz), 3))
    buffer.setAttribute('color', new BufferAttribute(Float32Array.from(rgb), 3))
    return buffer
  }, [field, range])
  useEffect(() => () => geometry.dispose(), [geometry])
  return <lineSegments geometry={geometry}>
    <lineBasicMaterial vertexColors transparent opacity={.37} depthWrite={false} />
  </lineSegments>
}

export default function Case03Canvas({
  anatomy, field, scale, mode, navigation, playing, playbackRate, showSurface, showLabels, onUnavailable, onReady,
}: {
  anatomy: Case03Geometry
  field: Case03Field | undefined
  scale: Case03Study['scale']
  mode: Mode
  navigation?: { command: ViewCommand }
  playing: boolean
  playbackRate: number
  showSurface: boolean
  showLabels: boolean
  onUnavailable: () => void
  onReady: () => void
}) {
  return <Canvas camera={{ position: [.45, .4, 6.7], fov: 42, near: .1, far: 30 }} dpr={[1, 1.5]}
    frameloop={playing && mode === 'tracks' ? 'always' : 'demand'} onCreated={onReady}>
    <ContextFallback onUnavailable={onUnavailable} />
    <ambientLight intensity={1.15} />
    <directionalLight position={[2, 4, 4]} intensity={2.5} color="#c7fdff" />
    {showSurface && <Surface anatomy={anatomy} solid={mode === 'geometry'} />}
    {showLabels && (Object.entries(anatomy.markers) as [Port, [number, number, number]][]).map(([name, position]) =>
      <group key={name} position={position}>
        <mesh renderOrder={3}><sphereGeometry args={[.063, 12, 12]} /><meshBasicMaterial depthTest={false} color="#ffcb91" /></mesh>
        <Html distanceFactor={6} center style={{pointerEvents: 'none'}}><span className="case03-marker">{portLabels[name]}</span></Html>
      </group>)}
    {field && (mode === 'speed' || mode === 'pressure') && <FieldCloud field={field} kind={mode} range={scale[mode]} />}
    {field && mode === 'tracks' && <>
      <TrackLines field={field} range={scale.speed} />
      <Particles field={field} range={scale.speed} playing={playing} playbackRate={playbackRate} />
    </>}
    <Controls rotating={false} navigation={navigation} />
  </Canvas>
}
