import { useRef, useState } from 'react'
import { motion } from 'motion/react'
import { Activity, ArrowLeft, ArrowRight, Binary, Box, CircleCheck, Layers3, Microscope, Play, ScanLine, SlidersHorizontal, Wind } from 'lucide-react'
import { asset, experiments, pipeline, proximal } from '../data/projectData'
import { workflowEvidence } from '../data/exhibitData'
import { AirwayStill } from './AirwayViewer'
import { SliceImage } from './CaseStudy'
import { ExperimentPanel, NumericalChecks, ReportLink } from './Experiments'

const icons = [ScanLine, Layers3, Box, SlidersHorizontal, Binary, Wind, Activity, Microscope, CircleCheck]

function WorkflowVisual({ step }: { step: number }) {
  if (step < 2) return <div className="workflow-media">
    <SliceImage plane="axial" index={560} opacity={step === 1 ? .72 : 0}
      alt={step === 0 ? 'Original Case 01 axial CT at the tracheal level' : 'The same axial CT with the aligned airway annotation in teal'} />
  </div>
  if (step < 4) return <div className="workflow-media"><AirwayStill model={step === 2 ? 'full' : 'proximal'} /></div>
  if (step === 5) return <div className="workflow-boundaries">
    <p className="eyebrow">Illustrative boundary diagram</p>
    <div className="boundary-inlet"><Wind size={18} /> Tracheal inlet <strong>{proximal.flow} L/min imposed</strong></div>
    <div aria-hidden="true" className="boundary-lines" />
    <div className="boundary-outlets">
      <div>Right main bronchus <strong>{proximal.capPressure} Pa gauge</strong></div>
      <div>Left main bronchus <strong>{proximal.capPressure} Pa gauge</strong></div>
    </div>
    <p>Wall · rigid, stationary and no slip</p>
  </div>
  if (step === 6) return <NumericalChecks chart={false} />
  if (step === 8) return <ExperimentPanel experiment={experiments[0]} />
  return <div className="workflow-media">
    <img src={asset(step === 4 ? 'phase6-mesh-cut.png' : 'phase6-fields.png')}
      alt={step === 4 ? 'Oblique section through the accepted native volume mesh' : 'Recorded Phase 6 cell-centre static pressure and speed fields'} />
  </div>
}

export function Pipeline() {
  const [step, selectStep] = useState(0)
  const [guided, setGuided] = useState(false)
  const panel = useRef<HTMLHeadingElement>(null)
  const [title, tool, description] = pipeline[step]
  const { why, output, phase } = workflowEvidence[step]
  function move(index: number) {
    selectStep(index)
    requestAnimationFrame(() => panel.current?.focus())
  }
  return <>
    <div className="exhibit-actions workflow-launch">
      <button type="button" className="button primary" onClick={() => { setGuided(true); move(0) }}><Play size={16} fill="currentColor" /> {guided ? 'Restart walkthrough' : 'Launch guided walkthrough'}</button>
    </div>
    <div className="pipeline-grid">
      <ol className="pipeline-list" aria-label="Workflow stages">
        {pipeline.map(([label], index) => {
          const Icon = icons[index]
          return <li key={label} data-reached={index <= step}>
            <button type="button" aria-pressed={step === index}
              aria-controls="workflow-stage" onClick={() => move(index)}>
              <span className="step-icon"><Icon size={17} /></span><span>{label}</span>
            </button>
          </li>
        })}
      </ol>
      <div className="pipeline-panel" id="workflow-stage">
        <div className="workflow-progress" aria-hidden="true"><motion.span animate={{ width: `${100 * (step + 1) / pipeline.length}%` }} /></div>
        <div className="pipeline-copy">
          <p className="eyebrow">Stage {step + 1} of {pipeline.length} <span aria-hidden="true">·</span> <span>{tool}</span></p>
          <h3 tabIndex={-1} ref={panel}>{title}</h3>
          <p>{description}</p>
          <p><strong>Why it matters</strong> {why}</p>
        </div>
        <motion.figure key={step} className="workflow-artifact" initial={{ opacity: .25 }} animate={{ opacity: 1 }} transition={{ duration: .26 }}>
          <WorkflowVisual step={step} />
          <figcaption>{output}</figcaption>
        </motion.figure>
        <div className="workflow-footer">
          <ReportLink phase={phase} />
          <div className="exhibit-actions">
            <button type="button" className="button secondary" disabled={step === 0} onClick={() => move(step - 1)}><ArrowLeft size={16} /> Previous</button>
            {step < pipeline.length - 1
              ? <button type="button" className="button primary" onClick={() => move(step + 1)}>Next stage <ArrowRight size={16}/></button>
              : <a className="button primary" href="#evidence">Explore the evidence <ArrowRight size={16} /></a>}
          </div>
        </div>
      </div>
    </div>
  </>
}
