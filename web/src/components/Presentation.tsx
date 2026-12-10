import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import { ChevronLeft, ChevronRight, Maximize, Wind, X } from 'lucide-react'
import { AirwayStill } from './AirwayViewer'
import { asset, benchmarkError, experiments, number, proximal } from '../data/projectData'

const paired = experiments.find(set => set.id === 'paired')!
const slides = [
  { title: 'Why airway shape matters', text: 'The trachea carries air toward the lungs. A narrowed lumen can change velocity and the pressure required to sustain a prescribed flow.', cue: 'Start with the question. How much does a change in shape change the computed flow?', visual: 'full' },
  { title: 'Follow the airway tree', text: 'The trachea reaches the carina and divides into the main bronchi. The 3D surface traces the air-filled lumen reconstructed from AeroPath Case 01.', cue: 'Point to the central split and then the smaller branches.', visual: 'full' },
  { title: 'An experiment in geometry', text: 'A computational model lets us hold airflow and air properties fixed while changing one geometric feature. A straight pipe gives us an analytical reference.', cue: 'Introduce CFD as a controlled numerical experiment.', visual: 'benchmark' },
  { title: 'From CT to a solvable model', text: 'Segment the lumen, reconstruct and check the surface, generate volume cells, then prescribe inlet flow, outlet pressure and no-slip walls before solving.', cue: 'Point out where a failure in geometry or mesh can stop a case.', visual: 'mesh' },
  { title: 'Compare the two airways', text: 'At matched inlet flow, halving the area in the synthetic throat doubles its mean axial speed and produces a greater plane-to-plane pressure drop.', cue: 'Read the pressure values with units and mention the sampling interval.', visual: 'paired' },
  { title: 'Keep the proximal anatomy', text: 'AeroPath Case 01 supplies the geometry. The prepared proximal model retains the trachea and both main bronchi, with one inlet and two outlet caps.', cue: 'Differentiate the anatomical reconstruction from the bounded CFD domain.', visual: 'proximal' },
  { title: 'Read the computed fields', text: `The proximal case converged at a prescribed ${proximal.flow} L/min. The right main bronchus carried about ${number(proximal.right, 0)}% of the outlet flow under the equal-pressure condition.`, cue: 'Explain what the velocity and pressure colours represent. The inlet is an engineering input.', visual: 'fields' },
  { title: 'Check the result and its limits', text: 'Residuals and terminal flux passed the numerical checks for the proximal case. The eccentric stenosis did not converge. Independent physiological data would be needed for physical validation.', cue: 'Distinguish numerical verification from physical validation.', visual: 'checks' },
  { title: 'What comes next', text: 'Improve geometry preparation and test asymmetric flows. Study time-dependent flow and wall motion, then compare against independent measurements.', cue: 'Close with a research direction and invite questions.', visual: 'proximal' },
] as const

function SlideVisual({ visual }: { visual: typeof slides[number]['visual'] }) {
  if (visual === 'full' || visual === 'proximal') return <AirwayStill model={visual} className="slide-anatomy" />
  if (visual === 'mesh' || visual === 'fields') {
    const mesh = visual === 'mesh'
    return <figure className="slide-image"><img src={asset(mesh ? 'phase2-mesh.png' : 'phase6-fields.png')}
      alt={mesh ? 'Phase 2 computational mesh figure' : 'Phase 6 static pressure and speed field figure'} />
      <figcaption>{mesh ? 'Synthetic Phase 2 mesh' : 'Recorded Phase 6 oblique band'}</figcaption></figure>
  }
  if (visual === 'benchmark') return <div className="slide-metric"><strong>{number(benchmarkError, 2)}%</strong><span>Fine-mesh pressure error versus the analytical pipe</span></div>
  if (visual === 'checks') return <div className="slide-metric"><strong>{proximal.imbalance.toExponential(2)}%</strong><span>Terminal mass imbalance in Phase 6</span></div>
  return <div className="slide-compare">{paired.samples.map(sample => <div key={sample.label}>
    <span>{sample.label}</span><strong>{number(sample.values.pressure, 5)} <small>Pa</small></strong>
  </div>)}</div>
}

export function Presentation({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [index, setIndex] = useState(0)
  const reduced = useReducedMotion()
  const slide = slides[index]
  const next = () => setIndex(i => Math.min(i + 1, slides.length - 1))
  const previous = () => setIndex(i => Math.max(i - 1, 0))
  useEffect(() => {
    const element = dialog.current
    const opener = document.activeElement
    element?.showModal()
    return () => {
      if (document.fullscreenElement === element) void document.exitFullscreen().catch(() => {})
      element?.close()
      if (opener instanceof HTMLElement) opener.focus()
    }
  }, [])
  return (
    <dialog ref={dialog} className="presentation" aria-label="RespiraFlow guided presentation" onCancel={event => {
      event.preventDefault()
      onClose()
    }} onKeyDown={event => {
      if (event.key === 'Escape') { event.preventDefault(); onClose() }
      if (event.key === 'ArrowRight' || event.key === 'PageDown') { event.preventDefault(); next() }
      if (event.key === 'ArrowLeft' || event.key === 'PageUp') { event.preventDefault(); previous() }
      if (event.key === 'Home') { event.preventDefault(); setIndex(0) }
      if (event.key === 'End') { event.preventDefault(); setIndex(slides.length - 1) }
    }}>
      <div className="presentation-top">
        <span className="brand"><span className="brand-mark"><Wind size={18} /></span> RespiraFlow</span>
        <span className="eyebrow">Guided presentation</span>
        <div className="presentation-actions">
          {document.fullscreenEnabled && <button type="button" className="icon-button" aria-label="Toggle fullscreen"
            onClick={() => {
              const action = document.fullscreenElement ? document.exitFullscreen() : dialog.current?.requestFullscreen()
              void action?.catch(() => {})
            }}><Maximize size={19} /></button>}
          <button type="button" className="icon-button" aria-label="Exit presentation" onClick={onClose}><X size={22} /></button>
        </div>
      </div>
      <div className="presentation-body">
        <AnimatePresence mode="wait">
          <motion.div className="slide-grid" key={index} initial={{ opacity: 0, y: reduced ? 0 : 12 }} animate={{opacity: 1,y: 0}}
            exit={{opacity: 0, y: reduced ? 0 : -8}} transition={{duration: reduced ? 0 : .2}}>
            <div aria-live="polite"><h2>{slide.title}</h2><p>{slide.text}</p><aside>{slide.cue}</aside></div>
            <div className="slide-visual"><SlideVisual visual={slide.visual} /></div>
          </motion.div>
        </AnimatePresence>
      </div>
      <div className="presentation-bottom">
        <button type="button" className="button secondary" disabled={index === 0} onClick={previous}><ChevronLeft size={19} /> Previous</button>
        <div className="slide-position" aria-label={`Slide ${index + 1} of ${slides.length}`}>
          <span>{index + 1} / {slides.length}</span>
          <div className="slide-progress">{slides.map((item, i) => <button type="button" key={item.title} title={item.title}
            aria-label={`Go to slide ${i + 1}: ${item.title}`} aria-current={i === index ? 'step' : undefined}
            onClick={() => setIndex(i)} />)}</div>
        </div>
        <button type="button" className="button primary" onClick={index === slides.length - 1 ? onClose : next}>
          {index === slides.length - 1 ? 'Finish' : 'Next'} <ChevronRight size={19} />
        </button>
      </div>
    </dialog>
  )
}
