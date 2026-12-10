import { Component, lazy, Suspense, useCallback, useEffect, useRef, useState, type ReactNode } from 'react'
import { useInView, useReducedMotion } from 'motion/react'
import { Box, Crosshair, Mouse, RotateCcw, Rotate3D, ZoomIn, ZoomOut } from 'lucide-react'
import { asset } from '../data/projectData'
import type { Plane } from '../data/exhibitData'
import type { ViewCommand } from './AirwayCanvas'

const AirwayCanvas = lazy(() => import('./AirwayCanvas'))

export class ViewerBoundary extends Component<{ children: ReactNode; onError: () => void }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch() { this.props.onError() }
  render() { return this.state.failed ? null : this.props.children }
}

let webglSupported: boolean | undefined
export function supportsWebGL() {
  if (webglSupported === undefined) {
    try {
      const context = document.createElement('canvas').getContext('webgl2')
      webglSupported = Boolean(context)
      context?.getExtension('WEBGL_lose_context')?.loseContext()
    } catch {
      webglSupported = false
    }
  }
  return webglSupported
}

const instructions = 'Drag to rotate. Scroll or pinch to zoom. Right drag or two fingers to pan. Use arrow keys to rotate and Shift plus arrow keys to pan.'

export function AirwayStill({ model = 'full', className = '' }: { model?: 'full' | 'proximal'; className?: string }) {
  return <img className={className} src={asset(`airway-${model}.png`)}
    alt={model === 'full' ? 'Rendered AeroPath Case 01 trachea and bronchial tree' : 'Rendered Phase 6 proximal trachea and two capped main bronchi'} />
}

export function AirwayViewer({ model, hero = false, plane, researchSurface }: {
  model: 'full' | 'proximal'; hero?: boolean; plane?: Plane
  researchSurface?: { id: string; modelUrl: string; stillUrl: string }
}) {
  const viewport = useRef<HTMLDivElement>(null)
  const inView = useInView(viewport, { margin: '150px 0px', once: true })
  const visible = useInView(viewport)
  const reduced = useReducedMotion()
  const [status, setStatus] = useState<'loading' | 'ready' | 'fallback'>('loading')
  const [rotating, setRotating] = useState(false)
  const [navigation, setNavigation] = useState<{ command: ViewCommand }>()
  const onReady = useCallback(() => setStatus('ready'), [])
  const onError = useCallback(() => setStatus('fallback'), [])
  useEffect(() => {
    if (inView && !supportsWebGL()) setStatus('fallback')
  }, [inView])
  const headline = model === 'full' ? 'Reconstructed airway' : 'Proximal CFD domain'
  const tools = [
    { label: 'Reset camera', icon: RotateCcw, run: () => setNavigation({ command: 'reset' }) },
    { label: 'Zoom in', icon: ZoomIn, run: () => setNavigation({command: 'in'}) },
    { label: 'Zoom out', icon: ZoomOut, run: () => setNavigation({command: 'out'}) },
    { label: 'Auto-rotate', icon: Rotate3D, run: () => setRotating(b => !b), pressed: rotating },
  ]
  return (
    <div ref={viewport} className={`viewer ${hero ? 'viewer--hero' : ''}`}>
      <div role="group" aria-label={`${headline} interactive 3D viewport`} className="viewport"
        tabIndex={status === 'ready' ? 0 : undefined} title={instructions}
        onKeyDown={event => {
          const keys: Partial<Record<string, Exclude<ViewCommand, `pan-${string}` | 'reset'>>> = {
            ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', '+': 'in', '=': 'in', '-': 'out',
          }
          const command = keys[event.key]
          if (command && status === 'ready') {
            event.preventDefault()
            setNavigation({ command: event.shiftKey && command !== 'in' && command !== 'out' ? `pan-${command}` : command })
          }
        }}>
        {researchSurface
          ? <img src={researchSurface.stillUrl} alt={`AeroPath Case ${researchSurface.id} airway reconstruction`}
              className={`viewer-still ${status === 'ready' ? 'viewer-still--hidden' : ''}`} />
          : <AirwayStill model={model} className={`viewer-still ${status === 'ready' ? 'viewer-still--hidden' : ''}`} />}
        {inView && status !== 'fallback' && <ViewerBoundary onError={onError}>
          <Suspense fallback={null}>
            <AirwayCanvas url={researchSurface?.modelUrl ?? asset(`airway-${model}.glb`)} onReady={onReady} onUnavailable={onError}
              rotating={rotating && visible && !reduced} navigation={navigation} plane={plane}
              fitHeight={researchSurface ? 3.04 : undefined} />
          </Suspense>
        </ViewerBoundary>}
      </div>
      <div className="figure-heading"><Box size={15} aria-hidden="true" /><span>AEROPATH <i /> CASE {researchSurface?.id ?? '01'}</span></div>
      <div className="viewport-marker" aria-hidden="true"><Crosshair size={16} /></div>
      <div className="figure-foot">
        <span role="status">{status === 'fallback' ? 'Static rendering' : status === 'ready' ? 'Interactive 3D' : 'Loading 3D surface'}</span>
        {status === 'ready' && <div className="viewer-tools">
          {tools.map(({ label, icon: Icon, run, pressed }) => (
            <button key={label} className="icon-button" type="button" aria-label={label} aria-pressed={pressed}
              title={label} onClick={run} disabled={label === 'Auto-rotate' && Boolean(reduced)}><Icon size={16} /></button>
          ))}
        </div>}
      </div>
      {!hero && <p className="viewer-help"><Mouse size={16} /> {status === 'fallback' ? 'Live 3D is unavailable. This image shows the selected surface.' : instructions}</p>}
    </div>
  )
}
