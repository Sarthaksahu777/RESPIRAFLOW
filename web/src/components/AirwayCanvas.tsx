import { Canvas, useThree } from '@react-three/fiber'
import { OrbitControls, useGLTF } from '@react-three/drei'
import { useEffect, useRef, type ComponentRef } from 'react'
import { Box3, Mesh, Spherical, Vector3 } from 'three'
import type { Plane } from '../data/exhibitData'

export type ViewCommand = 'reset' | 'in' | 'out' | 'left' | 'right' | 'up' | 'down' | 'pan-left' | 'pan-right' | 'pan-up' | 'pan-down'

export function ContextFallback({ onUnavailable }: { onUnavailable: () => void }) {
  const canvas = useThree(state => state.gl.domElement)
  useEffect(() => {
    canvas.addEventListener('webglcontextlost', onUnavailable)
    return () => canvas.removeEventListener('webglcontextlost', onUnavailable)
  }, [canvas, onUnavailable])
  return null
}

function Airway({ url, onReady, fitHeight }: { url: string; onReady: () => void; fitHeight: number }) {
  const { scene } = useGLTF(url, false, false)
  const model = scene.getObjectByProperty('type', 'Mesh')
  const height = new Box3().setFromObject(scene).getSize(new Vector3()).y
  useEffect(onReady, [onReady, url])
  if (!(model instanceof Mesh)) throw new Error('Airway surface could not be read')
  return (
    <mesh geometry={model.geometry} scale={fitHeight / height}>
      <meshStandardMaterial color="#47dddf" roughness={.48} metalness={.25} />
    </mesh>
  )
}

const planeCamera = {
  axial: [0, -5.4, 1.8],
  coronal: [0, .18, 5.7],
  sagittal: [5.7, .18, 0],
} as const

export function Controls({ rotating, navigation, plane }: {
  rotating: boolean; navigation: { command: ViewCommand } | undefined; plane?: Plane
}) {
  const ref = useRef<ComponentRef<typeof OrbitControls>>(null)
  useEffect(() => {
    const controls = ref.current
    if (!controls || !plane) return
    controls.target.set(0, 0, 0)
    const [x, y, z] = planeCamera[plane]
    controls.object.position.set(x, y, z)
    controls.update()
    controls.saveState()
  }, [plane])
  useEffect(() => {
    const controls = ref.current
    if (!controls || !navigation) return
    const direction = navigation.command
    if (direction === 'reset') {
      controls.reset()
      return
    }
    const relative = controls.object.position.clone().sub(controls.target)
    const orbit = new Spherical().setFromVector3(relative)
    if (direction.startsWith('pan')) {
      const camera = controls.object
      camera.updateMatrixWorld()
      const axis = new Vector3().setFromMatrixColumn(camera.matrixWorld, direction === 'pan-left' || direction === 'pan-right' ? 0 : 1)
      const sign = direction === 'pan-left' || direction === 'pan-down' ? -1 : 1
      const shift = axis.multiplyScalar(sign * orbit.radius * .045)
      controls.target.add(shift)
      camera.position.add(shift)
    } else {
      if (direction === 'in' || direction === 'out') orbit.radius *= direction === 'in' ? .86 : 1.16
      if (direction === 'left' || direction === 'right') orbit.theta += direction === 'left' ? -.16 : .16
      if (direction === 'up' || direction === 'down') orbit.phi += direction === 'up' ? -.13 : .13
      orbit.makeSafe()
      controls.object.position.copy(controls.target).add(relative.setFromSpherical(orbit))
    }
    controls.update()
  }, [navigation])

  return <OrbitControls ref={ref} makeDefault enableDamping dampingFactor={.12} enablePan
    minDistance={2.5} maxDistance={16} autoRotate={rotating} autoRotateSpeed={.7} screenSpacePanning />
}

export default function AirwayCanvas({ url, onReady, onUnavailable, rotating, navigation, plane, fitHeight = 3.42 }: {
  url: string; onReady: () => void; onUnavailable: () => void; rotating: boolean;
  navigation: { command: ViewCommand } | undefined
  plane?: Plane
  fitHeight?: number
}) {
  return (
    <Canvas
      dpr={[1, 1.55]}
      camera={{ position: [.72, .18, 5.7], fov: 40, near: .1, far: 35 }}
      gl={{ powerPreference: 'high-performance', antialias: true, alpha: true }}
      frameloop={rotating ? 'always' : 'demand'}
    >
      <ambientLight intensity={.92} color="#55a5c9" />
      <directionalLight color="#b3ffff" position={[-3, 4, 5]} intensity={2.6} />
      <directionalLight color="#1bddfa" position={[4, -.3, -3]} intensity={2.25} />
      <directionalLight color="#366e9a" position={[3, -3, 4]} intensity={.55} />
      <ContextFallback onUnavailable={onUnavailable} />
      <Airway url={url} onReady={onReady} fitHeight={fitHeight} />
      <Controls rotating={rotating} navigation={navigation} plane={plane} />
    </Canvas>
  )
}
