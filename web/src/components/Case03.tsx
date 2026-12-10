import { useEffect, useRef, useState } from 'react'
import { useInView } from 'motion/react'
import { Pause, Play } from 'lucide-react'
import { number } from '../data/projectData'
import { portLabels, pressureColors, speedColors, type Case03Field, type Mode } from '../data/case03'
import { caseAsset, fetchResearch, nativeAsset, sectionPorts, type AirwayCase, type FieldKind, type ResearchCatalog, type SectionPort } from '../data/researchCore'
import { CaseSelect } from './AirwayExplorer'
import { ResearchViewport } from './ResearchViewport'
import { supportsWebGL } from './AirwayViewer'

const fieldModes = { speed: 'Velocity', pressure: 'Pressure', tracks: 'Streamline animation', geometry: 'Geometry' } as const
const observations: Record<Mode, string> = {
  geometry: 'Find the trachea at the top and follow it to the fork. The labelled openings mark where air enters and leaves the model.',
  speed: 'Look for brighter regions where air moves faster. Follow them from the inlet into the two branches.',
  pressure: 'Follow the colour from the inlet toward each branch. Brighter colours indicate higher static pressure relative to the prescribed outlet pressure.',
  tracks: 'Follow the paths from the inlet to each outlet. Colour shows local speed. Use the outlet percentages to compare how much air takes each branch.',
}
const sectionObservations: Record<SectionPort, string> = {
  inlet: 'Start here to see how the field varies across the incoming airway.',
  outlet_right: 'Compare this section with the left outlet. Both planes are the same distance inside their respective openings.',
  outlet_left: 'Compare this section with the right outlet. Both planes are the same distance inside their respective openings.',
}

function SectionImage({ id, rate, kind, port, catalog }: {
  id: AirwayCase; rate: number; kind: FieldKind; port: SectionPort; catalog: ResearchCatalog
}) {
  return <figure className="core-section">
    <img src={caseAsset(id, `${rate}-${port}-${kind}.png`)}
      alt={`Case ${id} ${kind === 'speed' ? 'speed' : 'static pressure'} section at the ${portLabels[port].toLowerCase()}, ${rate} L/min`} />
    <figcaption>{portLabels[port]} · {catalog.section_offset_mm} mm inside the cap · {catalog.section_width_mm} mm field of view</figcaption>
  </figure>
}

function FieldLegend({ kind, range }: { kind: FieldKind; range: [number, number] }) {
  const unit = kind === 'pressure' ? 'Pa' : 'm/s'
  const colors = kind === 'pressure' ? pressureColors : speedColors
  return <div className="field-legend">
    <strong>{kind === 'pressure' ? 'Static gauge pressure' : 'Speed'} ({unit}) · selected run scale</strong>
    <div className="case03-scale"><span>{number(range[0], 2)}</span>
      <i style={{ background: `linear-gradient(90deg, ${colors.join(',')})` }} />
      <span>{number(range[1], 2)}</span>
    </div>
  </div>
}

export function Case03({ catalog, id, onCaseChange, initialMode = 'geometry', researchView = false }: {
  catalog: ResearchCatalog; id: AirwayCase; onCaseChange?: (id: AirwayCase) => void; initialMode?: Mode; researchView?: boolean
}) {
  const viewport = useRef<HTMLDivElement>(null)
  const eligible = useInView(viewport, { margin: '150px 0px', once: true })
  const [rate, setRate] = useState(6)
  const [mode, setMode] = useState<Mode>(initialMode)
  const [view, setView] = useState<'3d' | 'section'>('3d')
  const [port, setPort] = useState<SectionPort>('inlet')
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [showSurface, setSurface] = useState(true)
  const [error, setError] = useState('')
  const [payload, setPayload] = useState<{ rate: number; data: Case03Field }>()
  const research = catalog.cases[id]
  const outcome = research.flow_rates.find(flow => flow.rate === rate)
  const needsField = mode !== 'geometry' && view === '3d'
  const field = payload?.rate === rate ? payload.data : undefined
  useEffect(() => {
    if (!eligible || !needsField || !outcome?.accepted || field || !supportsWebGL()) return
    const controller = new AbortController()
    fetchResearch<Case03Field>(nativeAsset(id, `flow-${rate}.json`), controller.signal)
      .then(data => { setPayload({ rate, data }); setError('') })
      .catch(() => { if (!controller.signal.aborted) setError('The selected 3D field could not be loaded.') })
    return () => controller.abort()
  }, [eligible, needsField, id, rate, field, outcome])

  const kind = mode === 'pressure' ? 'pressure' : 'speed'
  const scale = outcome?.scale ?? catalog.scale
  const section = <SectionImage id={id} rate={rate} kind={kind} port={port} catalog={catalog} />
  return <div className="research-workspace">
    <div className="simulation-context">
      <strong>AeroPath Case {id} · {rate} L/min at the inlet</strong>
      <span>{id === '03' ? 'Original reconstructed airway used as the narrowing study baseline.' : 'A second reconstructed airway for comparing anatomy at the same flow.'}</span>
    </div>
    <div className="research-toolbar">
      {onCaseChange && <CaseSelect id={id} onChange={onCaseChange} />}
      <div className="model-switch" role="group" aria-label="Recorded inlet flow">
        {research.flow_rates.map(flow => <button type="button" key={flow.rate} aria-pressed={flow.rate === rate} disabled={!flow.accepted}
          onClick={() => {
            if (rate === flow.rate) return
            setRate(flow.rate); setPlaying(false); setError(''); setPayload(undefined)
          }}>{flow.rate} L/min</button>)}
      </div>
    </div>
    <div className="research-toolbar research-field-toolbar">
      <div className="model-switch" role="group" aria-label="CFD field">
        {(Object.keys(fieldModes) as Mode[]).map(key => <button type="button" key={key} aria-pressed={mode === key}
          onClick={() => {
            setMode(key); setPlaying(false)
            if (key === 'geometry' || key === 'tracks') setView('3d')
          }}>{fieldModes[key]}</button>)}
      </div>
      <div className="model-switch" role="group" aria-label="Field display">
        <button type="button" aria-pressed={view === '3d'} onClick={() => setView('3d')}>3D field</button>
        <button type="button" aria-pressed={view === 'section'}
          onClick={() => {
            if (mode === 'geometry' || mode === 'tracks') setMode('speed')
            setView('section'); setPlaying(false)
          }}>Cross-section</button>
      </div>
    </div>
    <div className="case03-grid">
      <div ref={viewport} className="lab-visual">
        {view === 'section' ? <div className="section-panel">
          <label className="research-select">Section plane
            <select value={port} onChange={event => setPort(event.target.value as SectionPort)}>
              {sectionPorts.map(item => <option key={item} value={item}>{portLabels[item]}</option>)}
            </select>
          </label>
          {section}
        </div> : <ResearchViewport id={id} scale={scale} field={field} mode={mode}
          status={error || (needsField && !field ? 'Loading selected field' : undefined)}
          showSurface={mode === 'geometry' || showSurface} showLabels={mode === 'geometry'}
          playing={playing} playbackRate={.12 * speed}
          fallback={mode !== 'geometry' ? section : undefined}
          controls={mode === 'tracks' && <button type="button" className="icon-button" disabled={!field}
            aria-label={playing ? 'Pause particles' : 'Play particles'} onClick={() => setPlaying(active => !active)}>
            {playing ? <Pause size={16} /> : <Play size={16} />}
          </button>} />}
        {mode !== 'geometry' && <FieldLegend kind={kind} range={scale[kind]} />}
        {view === '3d' && mode !== 'geometry' && <div className="research-toolbar research-display-options">
          <label className="research-check"><input type="checkbox" checked={showSurface} onChange={event => setSurface(event.target.checked)} /> Show computational surface</label>
          {mode === 'tracks' && <label className="research-select">Playback speed
            <select value={speed} onChange={event => setSpeed(Number(event.target.value))}>
              <option value={.5}>0.5×</option><option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option>
            </select>
          </label>}
        </div>}
      </div>
      <aside className="anatomy-aside case03-summary research-readout">
        <h3>What to look for</h3>
        <p>{view === 'section' ? sectionObservations[port] : observations[mode]}</p>
        {view === 'section' && <p className="view-qualification">Colour shows {kind === 'speed' ? 'speed in metres per second (m/s)' : 'static gauge pressure in pascals (Pa)'}. The section uses the same scale as the 3D field.</p>}
        {view === '3d' && mode === 'geometry' && <button type="button" className="button secondary" onClick={() => setMode('speed')}>See how air moves</button>}
        {mode === 'tracks' && <p className="view-qualification">Particles trace a steady-state computed velocity field. Playback speed changes only how fast the trace is shown.</p>}
        {outcome?.accepted && <>
          <dl aria-label="Selected recorded results">
            <div><dt>Static pressure drop</dt><dd>{number(outcome.drop_pa, 5)} Pa</dd></div>
            <div><dt>Total-pressure loss</dt><dd>{number(outcome.total_loss_pa, 5)} Pa</dd></div>
            <div><dt>Peak / volume mean speed</dt><dd>{number(outcome.peak_m_s, 3)} / {number(outcome.mean_m_s, 3)} m/s</dd></div>
            <div><dt>Right / left outlet share</dt><dd>{number(outcome.right_pct, 2)}% / {number(outcome.left_pct, 2)}%</dd></div>
          </dl>
          <details className="run-checks" open={researchView || undefined}>
            <summary>Numerical verification</summary>
            <p>Passed mesh, residual, conservation and outlet-backflow checks.</p>
            <dl>
              <div><dt>Mass imbalance</dt><dd>{outcome.imbalance_pct.toExponential(2)}%</dd></div>
              <div><dt>Native cells</dt><dd>{number(research.cells, 0)}</dd></div>
              <div><dt>Solver iterations</dt><dd>{number(outcome.iterations, 0)}</dd></div>
              <div><dt>Inlet Reynolds number</dt><dd>{number(outcome.inlet_reynolds, 0)}</dd></div>
              {outcome.residuals && <div><dt>Largest terminal initial residual</dt><dd>{Math.max(...Object.values(outcome.residuals)).toExponential(2)}</dd></div>}
            </dl>
          </details>
        </>}
      </aside>
    </div>
    <div className="simulation-footer">
      <details className="run-checks" open={researchView || undefined}><summary>Engineering assumptions</summary>
        <p>Steady incompressible laminar air · prescribed inlet flow · equal outlet gauge pressures · rigid no-slip walls.
          Density {catalog.conditions.density_kg_m3} kg/m³ · dynamic viscosity {catalog.conditions.dynamic_viscosity_pa_s.toExponential(2)} Pa·s.</p>
      </details>
      {onCaseChange && <a className="text-link" href="#recorded-research">Compare airway shapes at the same flow</a>}
    </div>
  </div>
}
