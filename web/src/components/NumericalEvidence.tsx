import { useState } from 'react'
import { number } from '../data/projectData'
import { nativeAsset, type ResearchCatalog } from '../data/researchCore'

function EvidencePlot({ label, unit, points, maximum, digits }: {
  label: string; unit: string; points: { label: string; value: number }[]; maximum: number; digits: number
}) {
  const bottom = 121
  const top = 23
  const positions = points.map(({ value }, i) => [74 + i * 96, bottom - (bottom - top) * value / maximum])
  return <figure className="evidence-plot">
    <figcaption>{label} <span>({unit})</span></figcaption>
    <svg viewBox="0 0 320 153" role="img" aria-label={points.map(point => `${point.label}: ${number(point.value, digits)} ${unit}`).join(', ')}>
      {[0, maximum / 2, maximum].map(value => {
        const y = bottom - (bottom - top) * value / maximum
        return <g key={value}><path d={`M39 ${y} H302`} className="plot-grid" />
          <text x="35" y={y + 4} textAnchor="end">{number(value, 2)}</text></g>
      })}
      {positions.map(([x, y], i) => <g key={points[i].label}>
        <path d={`M${x} ${bottom} V${y}`} className="plot-stem" />
        <circle cx={x} cy={y} r="4" />
        <text x={x} y={y - 8} textAnchor="middle" className="plot-value">{number(points[i].value, digits)}</text>
        <text x={x} y="141" textAnchor="middle">{points[i].label}</text>
      </g>)}
    </svg>
  </figure>
}

export function NumericalEvidence({ catalog, research = false }: { catalog: ResearchCatalog; research?: boolean }) {
  const [study, setStudy] = useState<'mesh' | 'flow'>('mesh')
  const meshes = catalog.mesh_study.meshes
  const flows = catalog.cases['03'].flow_rates.filter(row => row.accepted)
  const atMesh = (key: 'drop_pa' | 'total_loss_pa') => meshes.map(row => ({ label: row.label, value: row[key] }))
  const atFlow = (key: 'drop_pa' | 'peak_m_s') => flows.map(row => ({ label: `${row.rate} L/min`, value: row[key] }))
  return <article className="research-workspace numerical-study">
    <div className="model-switch" role="group" aria-label="Numerical evidence study">
      <button type="button" aria-pressed={study === 'mesh'} onClick={() => setStudy('mesh')}>Mesh sensitivity</button>
      <button type="button" aria-pressed={study === 'flow'} onClick={() => setStudy('flow')}>Flow sweep</button>
    </div>
    {study === 'mesh' ? <>
      <h3>How much did the result change with mesh resolution?</h3>
      <p>Case 03, at 6 L/min. The static drop rose as the mesh got finer. Total-pressure loss rose from coarse to fine, then fell on the refined mesh.</p>
      <div className="evidence-plots">
        <EvidencePlot label="Static pressure drop" unit="Pa" points={atMesh('drop_pa')} maximum={.3} digits={5} />
        <EvidencePlot label="Total-pressure loss" unit="Pa" points={atMesh('total_loss_pa')} maximum={.16} digits={5} />
      </div>
      <p><strong>Mesh independence and formal grid convergence remain unresolved.</strong> These three calculations show how sensitive the predicted values were to the meshes used.</p>
      <details key="mesh" open={research || undefined}><summary>Cell counts and exact mesh comparison</summary>
        <div className="case03-table"><table>
          <thead><tr><th scope="col">Mesh</th><th scope="col">Cells</th><th scope="col">Static drop (Pa)</th><th scope="col">Total loss (Pa)</th></tr></thead>
          <tbody>{meshes.map(row => <tr key={row.label}><th scope="row">{row.label}</th><td>{number(row.cells, 0)}</td>
            <td>{number(row.drop_pa, 5)}</td><td>{number(row.total_loss_pa, 5)}</td></tr>)}</tbody>
        </table></div>
      </details>
      <a className="text-link" href={nativeAsset('03', 'mesh-convergence.png')}>Open archived mesh figure</a>
    </> : <>
      <h3>What changed when the prescribed inlet flow increased?</h3>
      <p>The same refined Case 03 geometry had larger static pressure drops and faster peak air speeds at the higher recorded rates.</p>
      <div className="evidence-plots">
        <EvidencePlot label="Static pressure drop" unit="Pa" points={atFlow('drop_pa')} maximum={.6} digits={5} />
        <EvidencePlot label="Peak speed" unit="m/s" points={atFlow('peak_m_s')} maximum={1.5} digits={3} />
      </div>
      <p>Reynolds number (Re) compares the importance of inertia and viscosity. These are three steady flow simulations at separate inlet settings.</p>
      <details key="flow" open={research || undefined}><summary>Exact flow sweep and Reynolds numbers</summary>
        <div className="case03-table"><table>
          <thead><tr><th scope="col">Inlet (L/min)</th><th scope="col">Inlet Re</th><th scope="col">Static drop (Pa)</th><th scope="col">Peak speed (m/s)</th></tr></thead>
          <tbody>{flows.map(row => <tr key={row.rate}><th scope="row">{row.rate}</th><td>{number(row.inlet_reynolds, 0)}</td>
            <td>{number(row.drop_pa, 5)}</td><td>{number(row.peak_m_s, 3)}</td></tr>)}</tbody>
        </table></div>
      </details>
    </>}
    <p className="engineering-note">Static drop compares static pressure between inlet and outlets. Total-pressure loss also accounts for kinetic energy in the moving air.</p>
  </article>
}
