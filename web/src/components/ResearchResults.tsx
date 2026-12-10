import { useState } from 'react'
import { ArrowDownRight } from 'lucide-react'
import { number } from '../data/projectData'
import { airwayCases, coreAsset, nativeAsset, type NarrowingVariant, type ResearchCatalog, type SectionOutline } from '../data/researchCore'
import { ComparisonField, PairLegend, useComparisonFields, usePairRange } from './ComparisonFields'

const variantLabels: Record<string, string> = {
  baseline: 'Baseline', area25: '25% narrowing', area50: '50% concentric',
  area65: '65% narrowing', eccentric50: '50% eccentric',
}

const questions = {
  severity: 'What changes with narrowing?',
  shape: 'Does shape matter at the same area?',
  anatomy: 'What does CFD add to CT?',
} as const

export type Question = keyof typeof questions
type Severity = Extract<NarrowingVariant, 'area25' | 'area50' | 'area65'>
type ComparisonSide = {
  name: string; outline: SectionOutline; static: number; total: number; right: number; area?: number
  peak: number; mean: number; field: string; throat?: number
}

function SectionTrace({ name, outline }: { name: string; outline: SectionOutline }) {
  return <svg className="comparison-section-trace" viewBox="-13 -13 26 26" role="img" aria-label={`${name} airway section outline`}>
    <path d="M-12 0H12 M0 -12V12" className="section-reference" />
    {outline.map((loop, index) => <polygon key={index} points={loop.map(([x, y]) => `${x},${-y}`).join(' ')} />)}
  </svg>
}

export function Investigation({ catalog, initialQuestion = 'severity', guided = false, research = false }: {
  catalog: ResearchCatalog; initialQuestion?: Question; guided?: boolean; research?: boolean
}) {
  const [question, setQuestion] = useState<Question>(initialQuestion)
  const [severity, setSeverity] = useState<Severity>('area65')
  const [selectedRate, setRate] = useState(6)
  const [layer, setLayer] = useState<'geometry' | 'speed' | 'pressure'>('geometry')
  const records = catalog.narrowing
  const rates = question === 'severity'
    ? [3, 6, 9].filter(rate => ['baseline', severity].every(
        id => records.verified.some(row => row.geometry === id && row.flow_l_min === rate)))
    : [6]
  const rate = rates.includes(selectedRate) ? selectedRate : 6
  function variant(id: NarrowingVariant): ComparisonSide | undefined {
    const row = records.verified.find(item => item.geometry === id && item.flow_l_min === rate)
    const shape = records.geometry[id]
    return row && { ...row, outline: shape.outline_mm, name: variantLabels[id], area: shape.minimum_area_mm2,
      field: row.comparison_field, throat: row.throat_bulk }
  }
  function airway(id: '02' | '03'): ComparisonSide | undefined {
    const geometry = catalog.cases[id]
    const row = geometry.flow_rates.find(item => item.rate === 6)
    if (!row?.accepted) return
    return { name: `Case ${id}`, outline: geometry.inlet_outline_mm,
      static: row.drop_pa, total: row.total_loss_pa, right: row.right_pct, area: geometry.minimum_pre_outlet_mm2,
      peak: row.peak_m_s, mean: row.mean_m_s, field: geometry.comparison_field }
  }
  const [left, right] = question === 'anatomy' ? [airway('03'), airway('02')]
    : question === 'shape' ? [variant('area50'), variant('eccentric50')] : [variant('baseline'), variant(severity)]
  const kind = layer === 'pressure' ? 'pressure' : 'speed'
  const { pair, failed } = useComparisonFields(layer !== 'geometry' ? left?.field : undefined, layer !== 'geometry' ? right?.field : undefined)
  const range = usePairRange(pair, kind)
  if (!left || !right) return <p role="status">This comparison requires two verified results.</p>
  const finding = question === 'severity'
    ? `Pressure loss rose from ${number(left.total, 3)} to ${number(right.total, 3)} Pa.`
    : question === 'shape'
      ? `With similar throat areas, shifting the narrowing increased right-branch flow from ${number(left.right, 1)}% to ${number(right.right, 1)}%.`
      : `With the same applied flow, Case 02 had a lower pressure loss and sent more air to the right branch.`
  const note = question === 'severity'
    ? 'The inlet and outlet openings stay the same. Try a different severity and compare pressure loss with the bulk speed through the throat.'
    : question === 'shape'
      ? 'The off-centre geometry also produced a larger pressure loss. A throat-area measurement alone misses where the narrowing sits and how it redirects flow.'
      : 'CT and reconstruction show differences in shape. CFD estimates pressure loss and flow split under the same engineering assumptions.'
  const limitation = question === 'severity'
    ? 'These are modelled narrowings in one reconstructed airway. The geometry screen rejected the 10, 20 and 30 mm lesions.'
    : question === 'shape'
      ? 'This is one matched-area comparison at 6 L/min. The eccentric run at 9 L/min failed steady convergence.'
      : 'The cases differ in segmentation and where the models were cut. Two reconstructed airways cannot establish a population trend or validate patient physiology.'
  return <div className="research-workspace investigation">
    {!guided && <div className="comparison-questions" role="group" aria-label="Research question">
      {(Object.keys(questions) as Question[]).map(id => <button type="button" key={id}
        aria-pressed={id === question} onClick={() => setQuestion(id)}>{questions[id]}</button>)}
    </div>}
    <div className="comparison-toolbar research-toolbar">
      <div className="model-switch" role="group" aria-label="Comparison layer">
        {(['geometry', 'speed', 'pressure'] as const).map(view => <button key={view} type="button"
          aria-pressed={layer === view} onClick={() => setLayer(view)}>
          {view === 'geometry' ? 'Geometry' : view === 'speed' ? 'Velocity field' : 'Pressure field'}
        </button>)}
      </div>
      {rates.length > 1 && <div className="model-switch" role="group" aria-label="Matched inlet flow">
        {rates.map(value => <button key={value} type="button" aria-pressed={rate === value}
          onClick={() => setRate(value)}>{value} L/min</button>)}
      </div>}
    </div>
    <div className="comparison-content">
      <div className="comparison-explanation">
        <p className="eyebrow">{question === 'anatomy' ? 'Two reconstructed airways' : 'Controlled Case 03 experiment'} · {rate} L/min</p>
        <h3 aria-live="polite">{finding}</h3>
        <p>{note}</p>
        {question === 'severity' && <div className="model-switch severity-select" role="group" aria-label="Narrowing severity">
          {(['area25', 'area50', 'area65'] as const).map(id => {
            const reduction = records.geometry[id].area_reduction_pct
            return <button type="button" key={id} aria-pressed={id === severity} onClick={() => setSeverity(id)}>
              {variantLabels[id]}{reduction !== undefined && <small> · {number(reduction, 1)}% measured</small>}
            </button>
          })}
        </div>}
      </div>
      <div className="comparison-pair" aria-label="Paired verified results">
        {layer !== 'geometry' && <div className="pair-scale">
          {range ? <PairLegend kind={kind} range={range} /> : <p role="status">
            {failed ? 'Saved fields could not be loaded. Geometry outlines are shown below.' : 'Loading the two saved sections…'}
          </p>}
        </div>}
        {[left, right].map((side, index) => <figure key={side.name}>
          <h4>{side.name}</h4>
          <div className="comparison-plane">
            {layer !== 'geometry' && pair && range
              ? <ComparisonField name={side.name} section={pair[index]} kind={kind} range={range} />
              : <SectionTrace name={side.name} outline={side.outline} />}
          </div>
          <dl>
            {question !== 'severity' && side.area !== undefined && <div><dt>{question === 'anatomy' ? 'Smallest pre-outlet area sampled' : 'Throat area'}</dt>
              <dd>{number(side.area, question === 'anatomy' ? 2 : 3)} mm²</dd></div>}
            <div><dt>Static pressure drop</dt><dd>{number(side.static, 5)} Pa</dd></div>
            <div><dt>Total-pressure loss</dt><dd>{number(side.total, 5)} Pa</dd></div>
            <div><dt>Peak speed</dt><dd>{number(side.peak, 3)} m/s</dd></div>
            {question === 'anatomy' && <div><dt>Volume-mean speed</dt><dd>{number(side.mean, 3)} m/s</dd></div>}
            {question === 'severity' && side.throat !== undefined && <div><dt>Bulk speed at throat</dt><dd>{number(side.throat, 3)} m/s</dd></div>}
            <div><dt>Flow to right branch</dt><dd>{number(side.right, 2)}%</dd></div>
          </dl>
        </figure>)}
        <p className="comparison-coordinates">{question === 'anatomy'
          ? `Sections ${catalog.section_offset_mm} mm inside each inlet, on the same physical scale.`
          : `Matched sections ${records.section_from_inlet_mm} mm from the inlet, on the same physical scale.`}
          {layer !== 'geometry' && (kind === 'speed' ? ' Look for brighter regions of faster air inside each opening.'
            : ' Compare the static gauge pressure at the same station. Brighter colours indicate higher pressure.')}</p>
      </div>
    </div>
    <div className="comparison-foot">
      <p>{limitation}</p>
      {!guided && <a className="text-link" href="#research-package">What can we conclude? <ArrowDownRight size={15} /></a>}
    </div>
    {research && <p className="engineering-note">The paired fields are spatial samples of the saved steady OpenFOAM solutions at the selected flow.
      Both runs prescribe inlet volume flow and equal outlet gauge pressures with rigid no-slip walls.
      {' '}<a className="text-link" href={coreAsset(question === 'anatomy' ? 'phase20_multicase_analysis.md' : 'phase19_stenosis_experiments.md')}>Open the source evidence</a>
    </p>}
  </div>
}

export function ResearchResults({ catalog, initialQuestion }: { catalog: ResearchCatalog; initialQuestion?: Question }) {
  const meshStudy = catalog.mesh_study
  return <>
    <Investigation catalog={catalog} initialQuestion={initialQuestion} />
    <details className="research-more research-tables"><summary>Open the recorded tables and numerical checks</summary>
    <div className="research-records">
    <article>
      <h3>Two reconstructed airways</h3>
      <p>Case 02 and Case 03 were solved at the same prescribed flow and outlet pressures. Domain shape and cap placement differ.</p>
      <div className="case03-table"><table>
        <caption>AeroPath proximal domains · 6 L/min</caption>
        <thead><tr><th scope="col">Case</th><th scope="col">Static drop (Pa)</th>
          <th scope="col">Total loss (Pa)</th><th scope="col">Right outlet (%)</th></tr></thead>
        <tbody>{airwayCases.map(id => {
          const row = catalog.cases[id].flow_rates.find(run => run.rate === 6)
          return row?.accepted && <tr key={id}><th scope="row">Case {id}</th>
            <td>{number(row.drop_pa, 5)}</td><td>{number(row.total_loss_pa, 5)}</td><td>{number(row.right_pct, 2)}</td></tr>
        })}</tbody>
      </table></div>
      <a className="text-link" href={coreAsset('phase20_multicase_analysis.md')}>Phase 20 comparison report</a>
    </article>
    <article>
      <h3>Controlled narrowing</h3>
      <p>Phase 19 changed the Case 03 wall over a short tracheal segment while preserving the cap geometry.</p>
      <div className="case03-table"><table>
        <caption>Verified Phase 19 runs · 6 L/min</caption>
        <thead><tr><th scope="col">Geometry</th><th scope="col">Static drop (Pa)</th>
          <th scope="col">Total loss (Pa)</th><th scope="col">Right outlet (%)</th></tr></thead>
        <tbody>{catalog.narrowing.verified.filter(row => row.flow_l_min === 6).map(row => <tr key={row.geometry}>
          <th scope="row">{variantLabels[row.geometry]}</th><td>{number(row.static, 5)}</td>
          <td>{number(row.total, 5)}</td><td>{number(row.right, 2)}</td>
        </tr>)}</tbody>
      </table></div>
      <p>The eccentric 9 L/min run failed steady convergence. The {catalog.narrowing.infeasible_lengths_mm.join(', ')} mm lesions failed the geometry screen.</p>
      <div className="exhibit-links">
        <a className="text-link" href={coreAsset('lesion-sections.png')}>Variant sections</a>
        <a className="text-link" href={coreAsset('phase19_stenosis_experiments.md')}>Phase 19 experiment report</a>
      </div>
      <details className="research-more"><summary>Other verified flow rates</summary>
        <div className="case03-table"><table>
          <thead><tr><th scope="col">Geometry</th><th scope="col">L/min</th><th scope="col">Static drop (Pa)</th>
            <th scope="col">Total loss (Pa)</th><th scope="col">Right outlet (%)</th></tr></thead>
          <tbody>{catalog.narrowing.verified.filter(row => row.flow_l_min !== 6).map(row => <tr key={`${row.geometry}-${row.flow_l_min}`}>
            <th scope="row">{variantLabels[row.geometry]}</th><td>{row.flow_l_min}</td><td>{number(row.static, 5)}</td>
            <td>{number(row.total, 5)}</td><td>{number(row.right, 2)}</td>
          </tr>)}</tbody>
        </table></div>
      </details>
    </article>
    <article>
      <h3>Mesh sensitivity</h3>
      <p>Case 03 passed numerical verification. The total-pressure loss varied non-monotonically with resolution. Formal mesh independence remains open.</p>
      <div className="case03-table"><table>
        <caption>Case 03 at 6 L/min · accepted meshes</caption>
        <thead><tr><th scope="col">Mesh</th><th scope="col">Cells</th><th scope="col">Static drop (Pa)</th><th scope="col">Total loss (Pa)</th></tr></thead>
        <tbody>{meshStudy.meshes.map(mesh => <tr key={mesh.label}><th scope="row">{mesh.label}</th>
          <td>{number(mesh.cells, 0)}</td><td>{number(mesh.drop_pa, 5)}</td><td>{number(mesh.total_loss_pa, 5)}</td></tr>)}</tbody>
      </table></div>
      <div className="exhibit-links">
        {([['mesh-convergence', 'Mesh sensitivity figure'], ['pressure-flow', 'Pressure and flow'], ['outlet-split', 'Outlet flow split'],
          ['speed-sections', 'Archived velocity sections'], ['pressure-sections', 'Archived pressure sections']] as const)
          .map(([file, label]) => <a key={file} className="text-link" href={nativeAsset('03', file + '.png')}>{label}</a>)}
      </div>
    </article>
    </div>
    </details>
  </>
}
