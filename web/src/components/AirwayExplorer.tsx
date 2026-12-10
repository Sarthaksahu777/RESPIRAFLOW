import { useState } from 'react'
import { number } from '../data/projectData'
import { portLabels } from '../data/case03'
import { airwayCases, caseAsset, ctPlanes, sectionPorts, type AirwayCase, type CTPlane, type ResearchCatalog } from '../data/researchCore'
import { AirwayViewer } from './AirwayViewer'
import { ResearchViewport } from './ResearchViewport'

const views = { domain: 'Computational domain', full: 'Full reconstruction', ct: 'CT & segmentation' } as const
const orientation: Record<CTPlane, [string, string, string, string]> = {
  coronal: ['L', 'R', 'S', 'I'], axial: ['L', 'R', 'A', 'P'], sagittal: ['P', 'A', 'S', 'I'],
}
const edges = ['left', 'right', 'top', 'bottom'] as const

export function CaseSelect({ id, onChange }: { id: AirwayCase; onChange: (id: AirwayCase) => void }) {
  return <div className="model-switch" role="group" aria-label="AeroPath case">
    {airwayCases.map(item => <button type="button" key={item} aria-pressed={item === id}
      onClick={() => onChange(item)}>Case {item}</button>)}
  </div>
}

export function AirwayExplorer({ catalog, id, onCaseChange, initialView = 'domain' }: {
  catalog: ResearchCatalog; id: AirwayCase; onCaseChange: (id: AirwayCase) => void; initialView?: keyof typeof views
}) {
  const [view, setView] = useState<keyof typeof views>(initialView)
  const [plane, setPlane] = useState<CTPlane>('coronal')
  const [mask, setMask] = useState(true)
  const [labels, setLabels] = useState(true)
  const anatomy = catalog.cases[id]

  return <div className="research-workspace">
    <div className="research-toolbar">
      <CaseSelect id={id} onChange={onCaseChange} />
      <div className="model-switch" role="group" aria-label="Anatomy view">
        {(Object.keys(views) as (keyof typeof views)[]).map(key => <button type="button" key={key}
          aria-pressed={view === key} onClick={() => setView(key)}>{views[key]}</button>)}
      </div>
    </div>
    <div className="case03-grid">
      {view === 'domain' && <ResearchViewport key={id} id={id} scale={catalog.scale} showLabels={labels} />}
      {view === 'full' && <AirwayViewer key={id} model="full" researchSurface={{
        id, modelUrl: caseAsset(id, 'full.glb'), stillUrl: caseAsset(id, 'full.png'),
      }} />}
      {view === 'ct' && <div className="core-ct">
        <div className="research-toolbar">
          <div className="model-switch" role="group" aria-label="CT plane">
            {ctPlanes.map(item => <button type="button" key={item} aria-pressed={plane === item} onClick={() => setPlane(item)}>
              {item[0].toUpperCase() + item.slice(1)}
            </button>)}
          </div>
          <label className="research-check"><input type="checkbox" checked={mask} onChange={event => setMask(event.target.checked)} /> Show airway mask</label>
        </div>
        <figure>
          <div className="core-ct-stack">
            <img src={caseAsset(id, `${plane}-ct.png`)} alt={`Case ${id} ${plane} CT slice near the carina`} />
            {mask && <img className="core-ct-mask" src={caseAsset(id, `${plane}-mask.png`)} alt="Airway segmentation overlay" />}
            {edges.map((edge, index) => <span className={`ct-axis ct-axis-${edge}`} key={edge}>{orientation[plane][index]}</span>)}
          </div>
          <figcaption>Case {id} · {plane} CT near the carina. Teal marks the labelled airway voxels.</figcaption>
        </figure>
      </div>}
      <aside className="anatomy-aside research-readout">
        <h3>{view === 'domain' ? 'Proximal airway' : view === 'full' ? 'Reconstructed lumen' : 'Image and annotation'}</h3>
        {view === 'domain' ? <>
          <p>The CFD domain keeps the trachea, carina and proximal main bronchi. Caps mark the prescribed inlet and both pressure outlets.</p>
          <label className="research-check"><input type="checkbox" checked={labels} onChange={event => setLabels(event.target.checked)} /> Show anatomical labels</label>
          <dl>
            {sectionPorts.map(port => <div key={port}><dt>{portLabels[port]} area</dt><dd>{number(anatomy.ports_mm2[port], 2)} mm²</dd></div>)}
            <div><dt>Enclosed volume</dt><dd>{number(anatomy.domain_volume_mm3, 1)} mm³</dd></div>
            <div><dt>Surface triangles</dt><dd>{number(anatomy.domain_triangles, 0)}</dd></div>
          </dl>
        </> : <>
          <p>{view === 'full' ? (id === '02' ? 'The dominant connected airway annotation is shown, including branches beyond the CFD cuts.'
            : 'The surface follows the labelled air space and includes branches beyond the CFD cuts.')
            : 'The grayscale CT records anatomy. The mask identifies the airway voxels used for surface reconstruction.'}</p>
          <dl>
            <div><dt>Native voxel spacing</dt><dd>{anatomy.ct.spacing_mm.map(value => number(value, 3)).join(' × ')} mm</dd></div>
            {view === 'full' && <div><dt>Surface triangles</dt><dd>{number(anatomy.full_triangles, 0)}</dd></div>}
          </dl>
        </>}
        <a className="text-link" href="#case03">Open this case in the CFD laboratory</a>
      </aside>
    </div>
  </div>
}
