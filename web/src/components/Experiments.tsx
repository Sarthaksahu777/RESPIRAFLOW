import { lazy, Suspense, useRef, useState, type ComponentProps } from 'react'
import { useInView } from 'motion/react'
import { Activity, BookOpen, ChevronDown, CircleAlert, CircleCheck, SlidersHorizontal } from 'lucide-react'
import { asset, experiments, findings, number, proximal, residualExperiment, source, splitExperiment, type Experiment } from '../data/projectData'
import { AirwayStill } from './AirwayViewer'

const Chart = lazy(() => import('./Chart'))
const labTabs = [
  { id: 'pipe', label: 'Benchmark', ids: ['pipe'] },
  { id: 'paired', label: 'Normal vs. narrowed', ids: ['paired'] },
  { id: 'controlled', label: 'Controlled tests', ids: ['area', 'length', 'flow'] },
  { id: 'sensitivity', label: 'Sensitivity', ids: ['mesh', 'profile', 'radius'] },
  { id: 'case', label: 'CT-derived CFD', ids: [] },
]

export function ReportLink({ phase }: { phase: Experiment['phase'] }) {
  return <a className="text-link" href={source(phase)} target="_blank" rel="noreferrer">
    <BookOpen size={15} /> Phase {phase} source report
  </a>
}

function DataTable({ experiment }: { experiment: Experiment }) {
  return <details className="data-details">
    <summary>Exact recorded values <ChevronDown size={16} /></summary>
    <div className="table-scroll">
      <table>
        <thead><tr><th scope="col">{experiment.axis}</th>
          {experiment.metrics.map(m => <th scope="col" key={m.id}>{m.label} ({m.unit})</th>)}</tr></thead>
        <tbody>{experiment.samples.map(s => <tr key={s.label}><th scope="row">{s.label}{s.detail && <small>{s.detail}</small>}</th>
          {experiment.metrics.map(m => <td key={m.id}>{s.values[m.id]}</td>)}</tr>)}</tbody>
      </table>
    </div>
  </details>
}

function ChartSlot(props: ComponentProps<typeof Chart>) {
  const element = useRef<HTMLDivElement>(null)
  const visible = useInView(element, { once: true, margin: '180px 0px' })
  const placeholder = <div className="scientific-chart chart-loading" role="status">Loading recorded values…</div>
  return <div ref={element}>
    {visible ? <Suspense fallback={placeholder}><Chart {...props} /></Suspense> : placeholder}
  </div>
}

export function ExperimentPanel({ experiment, playground = false }: { experiment: Experiment; playground?: boolean }) {
  const [metricId, setMetricId] = useState(experiment.metrics[0].id)
  const [selected, setSelected] = useState(0)
  const [compare, setCompare] = useState(false)
  const metric = experiment.metrics.find(item => item.id === metricId) ?? experiment.metrics[0]
  const current = experiment.samples[selected]
  const reference = experiment.samples[0]
  return <div className={`experiment-panel ${playground ? 'experiment-panel--playground' : ''}`}>
    <div className="experiment-copy">
      <p className="eyebrow"><Activity size={15} /> Recorded experiment</p>
      <h3>{experiment.title}</h3>
      <p>{experiment.description}</p>
      <p className="muted">{experiment.caveat}</p>
      <ReportLink phase={experiment.phase} />
      {playground && <div className="playground-readout" aria-live="polite">
        <span>{current.label} {current.detail && <small> · {current.detail}</small>}</span>
        <strong>{number(current.values[metric.id], metric.digits)} <small>{metric.unit}</small></strong>
        {compare && <p>First record ({reference.label}) {number(reference.values[metric.id], metric.digits)} {metric.unit}</p>}
      </div>}
    </div>
    <div className="experiment-graph">
      <label className="select-label">Measurement
        <select value={metric.id} onChange={event => setMetricId(event.target.value)}>
          {experiment.metrics.map(m => <option key={m.id} value={m.id}>{m.label} ({m.unit})</option>)}
        </select>
      </label>
      <ChartSlot experiment={experiment} metric={metric} selection={playground ? selected : -1} onPick={playground ? setSelected : undefined} />
      {metric.reference !== undefined && <p className="chart-reference">Dashed line · {experiment.id === 'pipe' ? 'Analytical reference' : 'Convergence limit'} {metric.reference} {metric.unit}</p>}
      {playground && <div className="playground-controls">
        <label>Recorded case <input type="range" aria-label="Recorded case" aria-valuetext={current.label}
          min={0} max={experiment.samples.length - 1} step={1} value={selected}
          onChange={event => setSelected(Number(event.target.value))} /></label>
        <label className="check"><input type="checkbox" checked={compare} onChange={event => setCompare(event.target.checked)} /> Compare to first record</label>
      </div>}
      <DataTable experiment={experiment} />
    </div>
  </div>
}

export function NumericalChecks({ chart = true }: { chart?: boolean }) {
  const metric = residualExperiment.metrics[0]
  return <div className="numerical-checks">
    <h4>Solver convergence and conservation</h4>
    <dl>
      <div><dt>Steady iterations</dt><dd>{proximal.iterations}</dd></div>
      <div><dt>Largest terminal initial residual</dt><dd>{proximal.residual.toExponential(2)} <small>limit {proximal.residualLimit.toExponential()}</small></dd></div>
      <div><dt>Terminal mass imbalance</dt><dd>{proximal.imbalance.toExponential(2)}% <small>limit {proximal.imbalanceLimit}%</small></dd></div>
    </dl>
    {chart && <>
      <ChartSlot experiment={residualExperiment} metric={metric} />
      <p className="chart-reference">Dashed line · convergence limit {proximal.residualLimit.toExponential()}</p>
      <DataTable experiment={residualExperiment} />
    </>}
    <p className="muted">{residualExperiment.caveat}</p>
    <a className="text-link" href={asset(proximal.verificationAsset)} target="_blank" rel="noreferrer"><BookOpen size={15} /> Phase 6 verification JSON</a>
  </div>
}

export function CasePanel() {
  const [display, setDisplay] = useState<'fields' | 'split' | 'domain' | 'checks'>('fields')
  const readings = [
    [number(proximal.flow, 0), 'L/min', 'Prescribed inlet flow'],
    [number(proximal.drop, 5), 'Pa', 'Static pressure drop'],
    [number(proximal.peak, 4), 'm/s', 'Peak cell-centre speed'],
    [number(proximal.resistance, 1), 'Pa·s/m³', 'Estimated resistance'],
  ]
  return <div className="case-panel">
    <div className="case-intro">
      <p className="eyebrow"><CircleCheck size={15} /> Mesh, convergence and conservation passed</p>
      <h3>{proximal.title}</h3>
      <p>{proximal.description} The domain uses one inlet and two capped outlets with equal static gauge pressure.</p>
      <div className="case-readings">{readings.map(([value, unit, label]) => <div key={label}><strong>{value} <small>{unit}</small></strong><span>{label}</span></div>)}</div>
      <p className="muted">{proximal.caveat}</p>
      <details className="data-details">
        <summary>Case assumptions <ChevronDown size={16} /></summary>
        <p className="muted">Steady laminar air at {proximal.inputs.temperature} °C. Density {proximal.inputs.density} kg/m³,
          dynamic viscosity {proximal.inputs.viscosity.toExponential(2)} Pa·s and outlet gauge pressure {proximal.capPressure} Pa.
          The walls are rigid and stationary with no slip.</p>
      </details>
      <ReportLink phase={6} />
    </div>
    <div className="case-visual">
      <div className="model-switch" aria-label="Phase 6 visualization">
        <button type="button" aria-pressed={display === 'fields'} onClick={() => setDisplay('fields')}>Pressure and velocity</button>
        <button type="button" aria-pressed={display === 'split'} onClick={() => setDisplay('split')}>Outlet flow chart</button>
        <button type="button" aria-pressed={display === 'domain'} onClick={() => setDisplay('domain')}>Computational domain</button>
        <button type="button" aria-pressed={display === 'checks'} onClick={() => setDisplay('checks')}>Numerical checks</button>
      </div>
      {display === 'fields' ? <figure className="field-figure">
        <a href={asset('phase6-fields.png')} target="_blank" rel="noreferrer" aria-label="Open the full pressure and velocity figure">
          <img src={asset('phase6-fields.png')} loading="lazy" alt="Side-by-side cell-centre static gauge pressure and speed in a 2 mm oblique airway band, with scales in pascals and metres per second." />
        </a>
        <figcaption>Recorded OpenFOAM fields across an oblique band. Select the image to enlarge.</figcaption>
      </figure> : display === 'split' ? <>
        <ChartSlot experiment={splitExperiment} metric={splitExperiment.metrics[0]} />
        <DataTable experiment={splitExperiment} />
      </> : display === 'domain' ? <div className="case-domain">
        <figure><AirwayStill model="proximal" /><figcaption>Prepared surface · {proximal.inlets} inlet and {proximal.outlets} outlets</figcaption></figure>
        <figure><img src={asset('phase6-mesh-cut.png')} alt="Oblique cut through the accepted Phase 6 native OpenFOAM mesh" />
          <figcaption>{number(proximal.cells, 0)} cells · {proximal.mesh.regions} connected region</figcaption></figure>
        <p>Native mesh check passed. Maximum skewness {proximal.mesh.maxSkewness}. Minimum cell determinant {proximal.mesh.minDeterminant}.</p>
      </div> : <NumericalChecks />}
    </div>
    <div className="case-branch">
      <h4>Computed branch flow</h4>
      <div className="split-bar" aria-hidden="true"><span style={{ width: `${proximal.right}%` }} /><span /></div>
      <div className="split-labels"><span>Right main <b>{number(proximal.right, 2)}%</b></span><span>Left main <b>{number(proximal.left, 2)}%</b></span></div>
    </div>
    <div className="case-summary">
      <span>{number(proximal.cells, 0)} cells</span><span>{proximal.iterations} steady iterations</span><span>{proximal.imbalance.toExponential(2)}% terminal mass imbalance</span>
    </div>
  </div>
}

export function Lab({ initialTab = 'paired' }: { initialTab?: 'pipe' | 'paired' | 'case' }) {
  const [tab, setTab] = useState<string>(initialTab)
  const [selected, setSelected] = useState<string>(initialTab)
  const active = labTabs.find(group => group.id === tab) ?? labTabs[1]
  const dataset = experiments.find(exp => exp.id === selected) ?? experiments[1]
  const choose = (index: number) => {
    const item = labTabs[index]
    setTab(item.id)
    if (item.ids.length) setSelected(item.ids[0])
  }
  return <div className="lab">
    <div className="tabs" role="tablist" aria-label="Simulation phases">
      {labTabs.map((item, index) => <button type="button" role="tab" id={`tab-${item.id}`} aria-controls="lab-panel"
        key={item.id} aria-selected={item.id === tab} tabIndex={item.id === tab ? 0 : -1}
        onClick={() => choose(index)} onKeyDown={event => {
          if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return
          event.preventDefault()
          const next = event.key === 'Home' ? 0 : event.key === 'End' ? labTabs.length - 1 :
            (index + (event.key === 'ArrowRight' ? 1 : -1) + labTabs.length) % labTabs.length
          choose(next)
          document.getElementById(`tab-${labTabs[next].id}`)?.focus()
        }}>{item.label}</button>)}
    </div>
    <div id="lab-panel" role="tabpanel" aria-labelledby={`tab-${tab}`}>
      {active.ids.length > 1 && <div className="subtabs" aria-label="Select an experiment">
        {active.ids.map(id => <button type="button" key={id} aria-pressed={selected === id} onClick={() => setSelected(id)}>
          {experiments.find(exp => exp.id === id)?.title}
        </button>)}
      </div>}
      {tab === 'case' ? <CasePanel /> : <ExperimentPanel experiment={dataset} key={dataset.id} />}
      {tab === 'paired' && <details className="lab-figure">
        <summary>View the original velocity comparison <ChevronDown size={16} /></summary>
        <img src={asset('phase2-velocity.png')} loading="lazy" alt="Phase 2 CFD velocity contours for the normal and symmetrically narrowed airway." />
      </details>}
      {(tab === 'controlled' || tab === 'sensitivity') && <>
        <p className="science-note"><CircleAlert size={19} /> <span><b>{findings.eccentric.title}.</b> {findings.eccentric.detail}</span></p>
        <details className="lab-figure">
          <summary>Inspect the recorded eccentric residuals <ChevronDown size={16} /></summary>
          <img src={asset('phase4-eccentric-residuals.png')} loading="lazy" alt="Recorded residual histories for unsuccessful eccentric stenosis runs." />
          <p className="muted">Diagnostic solver history for an unsuccessful experiment. Quantitative eccentric pressure and velocity remain unresolved.</p>
          <ReportLink phase={4} />
        </details>
      </>}
    </div>
  </div>
}

const playgroundSets = [...experiments, splitExperiment]

export function Playground() {
  const [selection, setSelection] = useState('area')
  const experiment = playgroundSets.find(item => item.id === selection) ?? playgroundSets[2]
  return <div className="lab playground">
    <div className="playground-head">
      <SlidersHorizontal size={20} aria-hidden="true" />
      <label>Dataset
        <select value={selection} onChange={event => setSelection(event.target.value)}>
          {playgroundSets.map(item => <option key={item.id} value={item.id}>Phase {item.phase} · {item.title}</option>)}
        </select>
      </label>
      <span>Archived CFD results</span>
    </div>
    <ExperimentPanel experiment={experiment} key={experiment.id} playground />
  </div>
}
