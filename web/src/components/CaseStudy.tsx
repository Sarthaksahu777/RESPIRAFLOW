import { useState } from 'react'
import { Box, ScanLine } from 'lucide-react'
import { ctAsset, ctPlanes, type Plane } from '../data/exhibitData'
import { anatomy, asset } from '../data/projectData'
import { AirwayViewer } from './AirwayViewer'
import { ReportLink } from './Experiments'

export function SliceImage({ plane, index, opacity = 0, alt }: { plane: Plane; index: number; opacity?: number; alt: string }) {
  return <div className="slice-image">
    <img src={asset(ctAsset(plane, index, 'ct'))} alt={alt} />
    <img className="slice-overlay" src={asset(ctAsset(plane, index, 'mask'))} alt="" style={{ opacity }} />
  </div>
}

export function CaseStudy() {
  const [plane, setPlane] = useState<Plane>('coronal')
  const [sliceIndex, setSliceIndex] = useState(0)
  const [layer, setLayer] = useState(true)
  const [opacity, setOpacity] = useState(65)
  const [sync, setSync] = useState(true)
  const active = ctPlanes.find(item => item.id === plane)!
  const slice = active.slices[sliceIndex]
  return <div className="case-study">
    <div className="ct-controls">
      <div className="model-switch" aria-label="CT plane">
        {ctPlanes.map(item => <button type="button" key={item.id} aria-pressed={plane === item.id}
          onClick={() => { setPlane(item.id); setSliceIndex(0) }}>{item.label}</button>)}
      </div>
      <label className="ct-select">Slice
        <select value={sliceIndex} onChange={event => setSliceIndex(Number(event.target.value))}>
          {active.slices.map((item, index) => <option key={item.index} value={index}>{item.label}</option>)}
        </select>
      </label>
    </div>
    <div className="case-study-grid">
      <figure className="ct-card">
        <div className="exhibit-card-heading"><ScanLine size={17} /> Original CT and airway annotation</div>
        <div className="ct-frame">
          <SliceImage plane={plane} index={slice.index} opacity={layer ? opacity / 100 : 0}
            alt={`AeroPath Case 01 ${active.label.toLowerCase()} CT at the ${slice.label.toLowerCase()}${layer && opacity > 0 ? ', with the airway lumen highlighted in teal' : ''}.`} />
          {active.directions.map((letter, index) => <span className={`ct-direction ct-direction-${index}`} key={index}>{letter}</span>)}
        </div>
        <div className="ct-layer-controls">
          <div className="model-switch" aria-label="CT image layer">
            <button type="button" aria-pressed={!layer} onClick={() => setLayer(false)}>CT only</button>
            <button type="button" aria-pressed={layer} onClick={() => setLayer(true)}>CT + airway mask</button>
          </div>
          <label>Mask opacity <input type="range" min="0" max="100" value={opacity} disabled={!layer}
            aria-valuetext={`${opacity}%`} onChange={event => setOpacity(Number(event.target.value))} />
            <output>{opacity}%</output></label>
        </div>
        <figcaption aria-live="polite"><strong>{active.label} · {slice.label}</strong> {slice.detail}</figcaption>
      </figure>
      <div className="ct-card">
        <div className="exhibit-card-heading"><Box size={17} /> Reconstructed lumen</div>
        <AirwayViewer model="full" plane={sync ? plane : undefined} />
        <label className="ct-sync"><input type="checkbox" checked={sync} onChange={event => setSync(event.target.checked)} /> Reorient 3D view when the CT plane changes</label>
        <p>The surface follows the supplied mask. Look for the trachea above the carina and the two main bronchi leaving the split. The camera follows the plane approximately and displays the whole surface.</p>
      </div>
    </div>
    <div className="ct-provenance">
      <p>Case 01 is one CT-derived anatomy. For this exhibit, RespiraFlow cropped and windowed representative slices and exported the aligned airway mask as a separate, tinted layer.</p>
      <div className="exhibit-links">
        <ReportLink phase={5} />
        <a className="text-link" href={asset('ATTRIBUTION.txt')} target="_blank" rel="noreferrer">AeroPath attribution and CC BY 4.0</a>
        <a className="text-link" href={anatomy.doi}>Dataset DOI</a>
      </div>
    </div>
  </div>
}
