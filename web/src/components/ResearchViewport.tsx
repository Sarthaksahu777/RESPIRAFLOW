import { lazy, Suspense, useCallback, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import { useInView } from 'motion/react'
import { RotateCcw, ZoomIn, ZoomOut } from 'lucide-react'
import { type Case03Field, type Case03Geometry, type Case03Study, type Mode } from '../data/case03'
import { caseAsset, fetchResearch, nativeAsset, type AirwayCase } from '../data/researchCore'
import { supportsWebGL, ViewerBoundary } from './AirwayViewer'
import type { ViewCommand } from './AirwayCanvas'

const Canvas = lazy(() => import('./Case03Canvas'))
const keys = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' } as const
const tools = [['reset', 'Reset camera', RotateCcw], ['in', 'Zoom in', ZoomIn], ['out', 'Zoom out', ZoomOut]] as const

export function ResearchViewport({ id, scale, mode = 'geometry', field, playing = false, playbackRate = .12,
  showSurface = true, showLabels = true, status, controls, fallback }: {
  id: AirwayCase
  scale: Case03Study['scale']
  mode?: Mode
  field?: Case03Field
  playing?: boolean
  playbackRate?: number
  showSurface?: boolean
  showLabels?: boolean
  status?: string
  controls?: ReactNode
  fallback?: ReactNode
}) {
  const viewport = useRef<HTMLDivElement>(null)
  const visible = useInView(viewport)
  const eligible = useInView(viewport, { margin: '180px 0px', once: true })
  const [anatomy, setAnatomy] = useState<Case03Geometry>()
  const [camera, setCamera] = useState<'pending' | 'ready' | 'fallback'>('pending')
  const [navigation, setNavigation] = useState<{ command: ViewCommand }>()
  const unavailable = useCallback(() => setCamera('fallback'), [])
  const ready = useCallback(() => setCamera('ready'), [])
  useEffect(() => {
    if (!eligible) return
    if (!supportsWebGL()) { unavailable(); return }
    const controller = new AbortController()
    fetchResearch<Case03Geometry>(nativeAsset(id, 'geometry.json'), controller.signal).then(setAnatomy)
      .catch(() => { if (!controller.signal.aborted) unavailable() })
    return () => controller.abort()
  }, [eligible, id, unavailable])

  function keyboard(event: KeyboardEvent) {
    const rotation = keys[event.key as keyof typeof keys]
    const command: ViewCommand | undefined = rotation ? (event.shiftKey ? `pan-${rotation}` : rotation)
      : event.key === '+' || event.key === '=' ? 'in' : event.key === '-' ? 'out' : undefined
    if (command && camera === 'ready') {
      event.preventDefault()
      setNavigation({ command })
    }
  }

  return <div className="viewer case03-viewer research-viewport" ref={viewport}>
    <div className="viewport" role="group" tabIndex={0} aria-label={`Case ${id} interactive 3D viewport`}
      title="Drag to rotate. Scroll to zoom. Right drag to pan. Use Shift with arrow keys to pan by keyboard."
      onKeyDown={keyboard}>
      {camera !== 'ready' && (camera === 'fallback' && fallback ? fallback
        : <img className="viewer-still" src={caseAsset(id, 'domain.png')} alt={`Case ${id} proximal computational surface`} />)}
      {anatomy && camera !== 'fallback' && <ViewerBoundary onError={unavailable}>
        <Suspense fallback={null}>
          <Canvas anatomy={anatomy} scale={scale} mode={mode} field={field} playing={playing && visible}
            showSurface={showSurface} showLabels={showLabels} playbackRate={playbackRate}
            navigation={navigation} onReady={ready} onUnavailable={unavailable} />
        </Suspense>
      </ViewerBoundary>}
    </div>
    <div className="figure-foot">
      <span role="status">{camera === 'fallback' ? (fallback ? 'Static section · selected run' : 'Static geometry')
        : camera === 'pending' ? 'Loading 3D airway' : status || `Interactive Case ${id}`}</span>
      {camera === 'ready' && <div className="viewer-tools">
        {controls}
        {tools.map(([command, label, Icon]) => <button key={command} type="button" className="icon-button"
          aria-label={label} title={label} onClick={() => setNavigation({ command })}><Icon size={16} /></button>)}
      </div>}
    </div>
  </div>
}
