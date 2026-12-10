import { useState } from 'react'
import { CircleAlert } from 'lucide-react'
import { evidenceMatrix, validation } from '../data/exhibitData'
import { asset, experiments, findings, number, proximal } from '../data/projectData'
import { AirwayViewer } from './AirwayViewer'
import { CaseStudy } from './CaseStudy'
import { ExperimentPanel, NumericalChecks, ReportLink } from './Experiments'

const comparisons = [
  { id: 'pipe', label: 'Numerical vs. analytical' },
  { id: 'paired', label: 'Normal vs. stenotic' },
  { id: 'geometry', label: 'Synthetic vs. CT-derived' },
  { id: 'reliability', label: 'Numerical reliability' },
  { id: 'anatomy', label: 'CT vs. reconstructed anatomy' },
] as const

function GeometryComparison() {
  const [selection, select] = useState('ct')
  const paired = experiments.find(experiment => experiment.id === 'paired')!
  const sample = paired.samples[selection === 'narrowed' ? 1 : 0]
  return <div className="geometry-comparison">
    <div className="model-switch" aria-label="Geometry to inspect">
      <button type="button" aria-pressed={selection === 'normal'} onClick={() => select('normal')}>Synthetic normal</button>
      <button type="button" aria-pressed={selection === 'narrowed'} onClick={() => select('narrowed')}>Synthetic stenotic</button>
      <button type="button" aria-pressed={selection === 'ct'} onClick={() => select('ct')}>CT-derived AeroPath</button>
    </div>
    <div className="case-study-grid">
      <figure className="ct-card geometry-reference">
        <div className="exhibit-card-heading">Phase 2 · Controlled shapes</div>
        <a href={asset('phase2-geometry.png')} target="_blank" rel="noreferrer" aria-label="Enlarge the original Phase 2 geometry figure">
          <img src={asset('phase2-geometry.png')} alt="Original Phase 2 geometry figure showing the normal and cosine-narrowed synthetic lumens." />
        </a>
        <figcaption>Both synthetic models use the same straight circular baseline. The stenotic model adds a symmetric cosine narrowing.</figcaption>
        <ReportLink phase={2} />
      </figure>
      <div className="ct-card">
        <div className="exhibit-card-heading">Case 01 · Reconstructed airway</div>
        <AirwayViewer model="full" />
      </div>
    </div>
    <div className="geometry-readout" aria-live="polite">
      {selection === 'ct' ? <>
        <h4>CT-derived AeroPath airway</h4>
        <p>Case 01 follows an irregular, branching anatomical lumen. The separate proximal CFD domain produced a pressure drop of {number(proximal.drop, 5)} Pa at a prescribed {proximal.flow} L/min.</p>
        <ReportLink phase={6} />
      </> : <>
        <h4>{selection === 'normal' ? 'Synthetic normal airway' : 'Synthetic stenotic airway'}</h4>
        <p>{selection === 'normal' ? 'The normal model has a constant radius.' : 'The narrowed model halves the cross-sectional area at the throat.'} The archived Phase 2 result was {number(sample.values.pressure, 8)} Pa across the sampling planes and {number(sample.values.throat, 6)} m/s mean throat speed.</p>
        <ReportLink phase={2} />
      </>}
      <p className="muted">Phase 2 isolates one geometry change at matched flow. Phase 6 uses different boundaries, geometry and pressure sampling. Its pressure value describes that separate operating point.</p>
    </div>
  </div>
}

type Comparison = (typeof comparisons)[number]['id']

export function ComparisonExplorer({ initial = 'pipe' }: { initial?: Comparison }) {
  const [selection, select] = useState<Comparison>(initial)
  return <div className="lab comparison-lab">
    <div className="comparison-controls model-switch" aria-label="Scientific comparison">
      {comparisons.map(item => <button type="button" key={item.id} aria-pressed={selection === item.id}
        onClick={() => select(item.id)}>{item.label}</button>)}
    </div>
    {(selection === 'pipe' || selection === 'paired') && <ExperimentPanel key={selection} experiment={experiments.find(item => item.id === selection)!} />}
    {selection === 'geometry' && <GeometryComparison />}
    {selection === 'anatomy' && <CaseStudy />}
    {selection === 'reliability' && <>
      <ExperimentPanel experiment={experiments.find(item => item.id === 'mesh')!} />
      <NumericalChecks />
    </>}
  </div>
}

export function EvidenceMatrix() {
  return <>
    <div className="matrix-heading">
      <h3>Scientific verification matrix</h3>
      <p>Each outcome applies to the documented geometry, operating conditions and acceptance checks.</p>
    </div>
    <div className="verification-matrix" role="list" aria-label="Verification outcomes">
      {evidenceMatrix.map(row => <article role="listitem" className="verification-card" key={row.test} data-outcome={row.state}>
        <div className="verification-head"><span className="eyebrow">Phase {row.phase}</span><span className="outcome">{row.state}</span></div>
        <h4>{row.test}</h4>
        <p><strong>{row.result}</strong> {row.meaning}</p>
        <p className="muted">{row.limit}</p>
        {row.report === 'pilot' ? <a className="text-link" href={findings.pilot.link} target="_blank" rel="noreferrer">Four-outlet pilot report</a> : <ReportLink phase={row.phase} />}
      </article>)}
    </div>
    <div className="validation-grid">
      {validation.map(item => <article key={item.title}><h4>{item.title}</h4><p>{item.text}</p></article>)}
    </div>
    <div className="validation-note">
      <CircleAlert size={22} />
      <div><h4>Independent measurements for Case 01</h4>
        <p>The project has patient-derived anatomical imaging and CFD-computed engineering outputs. The available Case 01 records provide no paired measurements of airflow, pressure drop, branch split or breathing timing. Physical or clinical validation would require suitable independent measurements and a study designed for the intended comparison.</p>
        <ReportLink phase={6} />
      </div>
    </div>
  </>
}
