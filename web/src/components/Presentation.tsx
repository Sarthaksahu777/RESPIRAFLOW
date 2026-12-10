import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, ChevronLeft, ChevronRight, Maximize, Wind, X } from 'lucide-react'
import { AirwayViewer } from './AirwayViewer'
import { Case03 } from './Case03'
import { Investigation } from './ResearchResults'
import { NumericalEvidence } from './NumericalEvidence'
import { caseAsset, coreAsset, type ResearchCatalog } from '../data/researchCore'

const slides = [
  { id: 'problem', target: 'problem', title: 'Why airway shape matters',
    visitor: 'CT shows airway anatomy. RespiraFlow asks what that shape means for air movement, pressure loss and the split between the two main branches.',
    research: 'The study compares a CT-derived baseline, controlled changes to its narrowed segment and an independently reconstructed airway under specified engineering conditions.',
    cue: 'Rotate the Case 03 reconstruction. Follow the main airway down to the two branches.' },
  { id: 'anatomy', target: 'explorer', title: 'From CT to a 3D airway',
    visitor: 'The airway is marked on the scan. Those labelled regions are joined into a surface that describes the space air can move through.',
    research: 'The CT and airway annotation share an image grid. The surface is derived from the segmentation; inlet and outlet cuts then define the proximal computational domain.',
    cue: 'Toggle the annotation, then rotate the corresponding full reconstruction.' },
  { id: 'pipeline', target: 'pipeline', title: 'How RespiraFlow works',
    visitor: 'A scan gives the shape. The flow calculation estimates how air moves when we specify how much enters and how the outlets are held.',
    research: 'OpenFOAM solves steady incompressible laminar flow on an accepted tetrahedral mesh, with prescribed inlet volume flow, equal outlet gauge pressures and rigid no-slip walls.',
    cue: 'The geometry and the engineering boundary conditions are separate inputs.' },
  { id: 'results', target: 'case03', title: 'Follow a baseline simulation',
    visitor: 'Watch for faster air in the windpipe and branches, then switch to pressure or follow a streamline to an outlet.',
    research: 'Open the verified Case 03 runs at 3, 6 or 9 L/min. Velocity and static gauge pressure are sampled from the saved fields. Particle traces follow the steady field.',
    cue: 'Rotate the live model, switch fields, or open a cross-section.' },
  { id: 'experiments', target: 'recorded-research', title: 'How much does narrowing change the flow?',
    visitor: 'Keep the inlet flow fixed and reduce the opening. Compare the faster flow through the narrowed section and the larger pressure drop.',
    research: 'Phase 19 varied narrowing on the Case 03 baseline. The 25% and 65% pairs support 6 L/min only. Baseline and 50% concentric also have verified 3 and 9 L/min runs.',
    cue: 'Choose a severity and compare the two saved velocity or pressure sections.' },
  { id: 'shape', target: 'recorded-research', title: 'Does the shape of a narrowing matter?',
    visitor: 'Two nearly equal openings can produce different results. Compare the centred narrowing with one shifted to the side.',
    research: 'The verified 6 L/min comparison holds throat area nearly constant. An eccentric 9 L/min run failed steady convergence and is excluded.',
    cue: 'Look at pressure loss and how much flow takes the right branch.' },
  { id: 'multicase', target: 'recorded-research', title: 'Compare two reconstructed airways',
    visitor: 'Case 02 and Case 03 had different pressure losses and flow splits at the same applied flow. The scans provide the shapes, and the solver estimates the airflow.',
    research: 'Phase 20 compares proximal domains under the same inlet flow and outlet pressure assumptions. Segmentation, cut placement and geometry all limit a direct physiological comparison.',
    cue: 'Switch between the inlet sections and calculated fields on a shared scale.' },
  { id: 'verification', target: 'research-package', title: 'Check what the numerical evidence supports',
    visitor: 'Changing mesh resolution changed the predictions. We also checked how results varied as the prescribed inlet flow increased.',
    research: 'Case 03 passed the recorded solver and flux checks. The mesh study lacks formal grid convergence and does not establish mesh independence. The wall shear estimate is a first-cell gradient proxy on an unlayered tetrahedral mesh.',
    cue: 'Check the separate static-drop and total-pressure-loss trends.' },
  { id: 'future', target: 'research-package', title: 'What the research demonstrated',
    visitor: 'Narrowing raised pressure loss in the model, and shifting a narrowing changed the flow split even at a similar throat area.',
    research: 'The controlled experiments and two-case comparison establish numerical findings for these geometries and engineering assumptions. Independent matched measurements are needed for physiological validation.',
    cue: 'Separate what CT shows, what CFD computes, and what would require a physical study.' },
] as const

export type Chapter = (typeof slides)[number]['id']

const chapterLabels: Record<Chapter, string> = {
  problem: 'Motivation', anatomy: 'CT and 3D anatomy', pipeline: 'CFD pipeline', results: 'Baseline flow',
  experiments: 'Narrowing severity', shape: 'Narrowing shape', multicase: 'Case 02 vs. 03',
  verification: 'Numerical evidence', future: 'Main findings',
}

const method = [
  ['CT annotation', 'Identify the airway lumen.'],
  ['Surface and mesh', 'Reconstruct the wall and subdivide the flow space.'],
  ['Flow settings', 'Specify inlet flow, outlet pressure and rigid walls.'],
  ['Simulation and checks', 'Calculate velocity and pressure, then check convergence and mass balance.'],
]

function StageVisual({ chapter, catalog, research }: { chapter: Chapter; catalog: ResearchCatalog; research: boolean }) {
  const [overlay, setOverlay] = useState(true)
  const airway = { id: '03', modelUrl: caseAsset('03', 'full.glb'), stillUrl: caseAsset('03', 'full.png') }
  switch (chapter) {
    case 'problem':
      return <AirwayViewer hero model="full" researchSurface={airway} />
    case 'anatomy':
      return <div className="presentation-anatomy">
        <figure className="slide-image">
          <div className="core-ct-stack">
            <img src={caseAsset('03', 'coronal-ct.png')} alt="Case 03 coronal CT" />
            {overlay && <img className="core-ct-mask" src={caseAsset('03', 'coronal-mask.png')} alt="Airway annotation" />}
          </div>
          <label className="research-check"><input type="checkbox" checked={overlay} onChange={event => setOverlay(event.target.checked)} /> Show airway annotation</label>
        </figure>
        <AirwayViewer hero model="full" researchSurface={airway} />
      </div>
    case 'pipeline':
      return <ol className="presentation-method">{method.map(([title, text]) => <li key={title}><strong>{title}</strong><p>{text}</p></li>)}</ol>
    case 'results':
      return <Case03 id="03" catalog={catalog} initialMode="speed" researchView={research} />
    case 'experiments': case 'shape': case 'multicase':
      return <Investigation catalog={catalog} initialQuestion={chapter === 'multicase' ? 'anatomy' : chapter === 'shape' ? 'shape' : 'severity'}
        guided research={research} />
    case 'verification':
      return <NumericalEvidence catalog={catalog} research={research} />
    case 'future':
      return <div className="presentation-findings">
        <div><h3>Established in the model</h3><p>At equal flow, increased narrowing raised predicted pressure loss. Off-centre narrowing changed outlet flow even at a similar throat area.</p></div>
        <div><h3>Still open</h3><p>Mesh independence, time-dependent breathing, and patient-level or population-level conclusions.</p></div>
        <a className="text-link" href={coreAsset('phase20_multicase_analysis.md')}>Read the archived two-case evidence</a>
      </div>
  }
}

export function Presentation({ chapter, catalog, onChapter, onClose, onExplore }: {
  chapter: Chapter; catalog?: ResearchCatalog; onChapter: (chapter: Chapter) => void; onClose: () => void
  onExplore: (target: string, chapter: Chapter) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const body = useRef<HTMLDivElement>(null)
  const ownsFullscreen = useRef(false)
  const [research, setResearch] = useState(false)
  const index = slides.findIndex(slide => slide.id === chapter)
  const slide = slides[index]
  const setIndex = (target: number) => onChapter(slides[target].id)
  const next = () => setIndex(Math.min(index + 1, slides.length - 1))
  const previous = () => setIndex(Math.max(index - 1, 0))
  useEffect(() => {
    const element = dialog.current
    const opener = document.activeElement
    element?.showModal()
    return () => {
      if (ownsFullscreen.current && document.fullscreenElement === document.documentElement) {
        void document.exitFullscreen().catch(() => {})
      }
      element?.close()
      if (opener instanceof HTMLElement) opener.focus()
    }
  }, [])
  useEffect(() => { if (body.current) body.current.scrollTop = 0 }, [chapter])

  return <dialog ref={dialog} className="presentation" aria-label="RespiraFlow guided presentation" onCancel={event => {
    event.preventDefault()
    onClose()
  }} onKeyDown={event => {
    if (event.key === 'Escape') { event.preventDefault(); onClose() }
    if (event.defaultPrevented || (event.target instanceof Element && event.target.closest('select, input, [aria-label$="interactive 3D viewport"]'))) return
    if (event.key === 'ArrowRight' || event.key === 'PageDown') { event.preventDefault(); next() }
    if (event.key === 'ArrowLeft' || event.key === 'PageUp') { event.preventDefault(); previous() }
    if (event.key === 'Home') { event.preventDefault(); setIndex(0) }
    if (event.key === 'End') { event.preventDefault(); setIndex(slides.length - 1) }
  }}>
    <div className="presentation-top">
      <span className="brand"><span className="brand-mark"><Wind size={18} /></span> RespiraFlow</span>
      <label className="presentation-jump">Jump to
        <select value={chapter} onChange={event => onChapter(event.target.value as Chapter)}>
          {slides.map(item => <option key={item.id} value={item.id}>{chapterLabels[item.id]}</option>)}
        </select>
      </label>
      <label className="presentation-jump presentation-audience">Explanation
        <select value={research ? 'research' : 'visitor'} onChange={event => setResearch(event.target.value === 'research')}>
          <option value="visitor">Visitor view</option><option value="research">Research view</option>
        </select>
      </label>
      <div className="presentation-actions">
        {document.fullscreenEnabled && <button type="button" className="icon-button" aria-label="Toggle fullscreen" onClick={async () => {
          try {
            if (document.fullscreenElement) {
              await document.exitFullscreen()
              ownsFullscreen.current = false
            } else {
              await document.documentElement.requestFullscreen()
              ownsFullscreen.current = true
              if (!dialog.current?.open) await document.exitFullscreen()
            }
          } catch { /* Fullscreen can be disabled by the browser or host. */ }
        }}><Maximize size={19} /></button>}
        <button type="button" className="icon-button" aria-label="Exit presentation" onClick={onClose}><X size={22} /></button>
      </div>
    </div>
    <div className="presentation-body" ref={body}>
      <div className="presentation-stage" key={chapter}>
        <div className="presentation-story" aria-live="polite">
          <h2>{slide.title}</h2><p>{research ? slide.research : slide.visitor}</p><p className="presentation-cue">{slide.cue}</p>
        </div>
        {catalog ? <StageVisual chapter={chapter} catalog={catalog} research={research} />
          : <p role="status">Saved research assets are unavailable here. You can still read the exhibit sections.</p>}
        <button type="button" className="button secondary slide-explore" onClick={() => onExplore(slide.target, chapter)}>
          Open exhibit section <ArrowUpRight size={16} />
        </button>
      </div>
    </div>
    <div className="presentation-bottom">
      <button type="button" className="button secondary" disabled={index === 0} onClick={previous}><ChevronLeft size={19} /> Previous</button>
      <div className="slide-position" aria-label={`Stage ${index + 1} of ${slides.length}`}>
        <span>{index + 1} / {slides.length}</span>
        <div className="slide-progress">{slides.map((item, i) => <button type="button" key={item.id} title={item.title}
          aria-label={`Go to stage ${i + 1}: ${item.title}`} aria-current={i === index ? 'step' : undefined}
          onClick={() => setIndex(i)} />)}</div>
      </div>
      <button type="button" className="button primary" onClick={index === slides.length - 1 ? onClose : next}>
        {index === slides.length - 1 ? 'Finish' : 'Next'} <ChevronRight size={19} />
      </button>
    </div>
  </dialog>
}
