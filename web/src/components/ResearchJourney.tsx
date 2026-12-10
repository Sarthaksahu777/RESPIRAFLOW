import { useState } from 'react'
import { ArrowDownRight, Box, Layers3, ScanLine, SearchCheck, Wind } from 'lucide-react'
import { speedColors } from '../data/case03'
import { number } from '../data/projectData'
import { caseAsset, coreAsset, nativeAsset, type ResearchCatalog } from '../data/researchCore'

const stages = [
  {
    title: 'CT anatomy', icon: ScanLine, summary: 'Identify the airway in the scan', headline: 'Find the space that carries air.',
    text: 'CT images show the airway and surrounding tissue. The coloured annotation marks the air-filled space used for reconstruction.',
    image: caseAsset('03', 'coronal-ct.png'), overlay: caseAsset('03', 'coronal-mask.png'),
    alt: 'Case 03 coronal CT with an airway annotation', caption: 'Case 03 · coronal CT and airway annotation',
    link: 'Explore the CT and annotation', target: '#explorer',
  },
  {
    title: '3D reconstruction', icon: Box, summary: 'Turn the annotation into a surface', headline: 'Build the airway in three dimensions.',
    text: 'The labelled space becomes a 3D surface. For the flow study, RespiraFlow keeps the windpipe and the start of each main bronchus and marks where air enters and leaves.',
    image: caseAsset('03', 'domain.png'), alt: 'Reconstructed Case 03 proximal airway with its two branches',
    caption: 'Case 03 · prepared airway surface', link: 'Rotate the reconstructed airway', target: '#explorer',
  },
  {
    title: 'CFD simulation', icon: Wind, summary: 'Calculate speed and pressure', headline: 'Ask how air moves through that shape.',
    text: 'Computational fluid dynamics (CFD) calculates flow through the 3D model at a specified inlet flow. Each run shows where air speeds up, how pressure changes and how much flow takes each branch.',
    image: caseAsset('03', '6-inlet-speed.png'), alt: 'Computed speed section near the Case 03 inlet at 6 litres per minute',
    caption: 'Case 03 · 6 L/min · speed near the inlet (m/s)', link: 'Open the computed velocity field', target: '#case03',
  },
  {
    title: 'Comparative analysis', icon: Layers3, summary: 'Change geometry and compare', headline: 'Hold the flow fixed and change the shape.',
    text: 'Start with the same Case 03 airway and vary the width or position of a narrowing. Then compare two independently reconstructed airways under the same flow settings.',
    image: coreAsset('lesion-sections.png'), alt: 'Measured cross-sectional outlines for four Case 03 narrowing variants',
    caption: 'Phase 19 · cross-sections from the controlled geometry variants', link: 'Compare the geometries', target: '#recorded-research',
  },
  {
    title: 'Scientific insight', icon: SearchCheck, summary: 'Interpret the evidence and limits', headline: 'Read the result and ask what it supports.',
    text: 'The calculations show how geometry can change pressure loss and flow division under specified conditions. Solver and mesh checks support those numerical results. Patient physiology and diagnosis require independent evidence.',
    image: nativeAsset('03', 'mesh-convergence.png'), alt: 'Archived Case 03 mesh sensitivity figure',
    caption: 'Case 03 · numerical sensitivity to mesh resolution', link: 'Read the evidence and limitations', target: '#research-package',
  },
] as const

export function ResearchJourney({ onExplore, catalog }: { onExplore: (stage: number) => void; catalog?: ResearchCatalog }) {
  const [index, setIndex] = useState(0)
  const stage = stages[index]
  const velocityScale = index === 2 ? catalog?.cases['03'].flow_rates.find(run => run.rate === 6)?.scale?.speed : undefined
  return <div className="research-journey">
    <ol className="journey-steps" aria-label="Research stages">
      {stages.map(({ icon: Icon, title, summary }, i) => <li key={title}>
        <button type="button" aria-current={index === i ? 'step' : undefined} aria-controls="journey-stage"
          onClick={() => setIndex(i)}><Icon size={19} aria-hidden="true" /><strong>{title}</strong><span>{summary}</span></button>
      </li>)}
    </ol>
    <div className="journey-stage" id="journey-stage" data-stage={index}>
      <div className="journey-stage-copy">
        <h3>{stage.headline}</h3>
        <p>{stage.text}</p>
        <a className="text-link" href={stage.target} onClick={() => onExplore(index)}>{stage.link} <ArrowDownRight size={15} /></a>
      </div>
      <figure>
        <div className="journey-image">
          <img src={stage.image} alt={stage.alt} loading="lazy" />
          {'overlay' in stage && <img className="journey-overlay" src={stage.overlay} alt="" loading="lazy" />}
        </div>
        {velocityScale && <div className="journey-legend" aria-label="Speed colour scale">
          <span>{number(velocityScale[0], 2)}</span>
          <i style={{ background: `linear-gradient(90deg, ${speedColors.join(',')})` }} />
          <span>{number(velocityScale[1], 2)} m/s</span>
        </div>}
        <figcaption>{stage.caption}</figcaption>
      </figure>
    </div>
  </div>
}
