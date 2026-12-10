import { useEffect, useRef, useState, type ReactNode } from 'react'
import { MotionConfig, motion } from 'motion/react'
import {
  Activity, Binary, BookOpen, Box, CircleAlert, CircleCheck, Layers3, Menu,
  Microscope, Play, ScanLine, SlidersHorizontal, Waves, Wind, X,
} from 'lucide-react'
import { AirwayStill, AirwayViewer } from './components/AirwayViewer'
import { Lab, Playground, ReportLink } from './components/Experiments'
import { Presentation } from './components/Presentation'
import { anatomy, asset, benchmarkError, findings, flowSchematic, number, pipeline, proximal } from './data/projectData'

const nav = [
  { id: 'anatomy', label: 'Anatomy' }, { id: 'cfd-lab', label: 'CFD Lab' },
  { id: 'pipeline', label: 'Pipeline' }, { id: 'evidence', label: 'Evidence' },
]

function Brand() {
  return <a className="brand" href="#top" aria-label="RespiraFlow home">
    <span className="brand-mark"><Wind size={21} strokeWidth={2.3} aria-hidden="true" /></span> Respira<span>Flow</span>
  </a>
}

function Header({ present }: { present: () => void }) {
  const [active, setActive] = useState('')
  const [menu, setMenu] = useState(false)
  const menuButton = useRef<HTMLButtonElement>(null)
  const links = useRef<HTMLElement>(null)
  useEffect(() => {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) if (entry.isIntersecting) setActive(entry.target.id)
    }, { rootMargin: '-18% 0px -67% 0px' })
    for (const id of ['top', ...nav.map(item => item.id)]) {
      const element = document.getElementById(id)
      if (element) observer.observe(element)
    }
    return () => observer.disconnect()
  }, [])
  useEffect(() => {
    if (menu && window.matchMedia('(max-width: 680px)').matches) links.current?.querySelector('a')?.focus()
  }, [menu])
  const dismissMenu = () => {
    setMenu(false)
    menuButton.current?.focus()
  }
  return <header className="site-header">
    <div className="shell header-inner">
      <Brand />
      <nav ref={links} id="main-navigation" className={menu ? 'nav-open' : ''} aria-label="Primary"
        onKeyDown={event => { if (event.key === 'Escape' && menu) dismissMenu() }}>
        {nav.map(item => <a key={item.id} href={`#${item.id}`} aria-current={active === item.id ? 'location' : undefined}
          onClick={() => setMenu(false)}>{item.label}</a>)}
      </nav>
      <button type="button" className="button header-present secondary" aria-label="Presentation" onClick={present}>
        <Play size={15} fill="currentColor" /> <span>Presentation</span>
      </button>
      <button ref={menuButton} type="button" className="icon-button menu-button" aria-label={menu ? 'Close navigation' : 'Open navigation'}
        aria-expanded={menu} aria-controls="main-navigation" onClick={() => setMenu(!menu)}>{menu ? <X size={22} /> : <Menu size={22} />}</button>
    </div>
  </header>
}

function Hero({ present }: { present: () => void }) {
  const achievements = [
    { icon: Activity, value: `${number(benchmarkError, 2)}%`, label: 'Fine-mesh error', detail: 'Straight-pipe analytical benchmark' },
    { icon: Layers3, value: number(proximal.cells, 0), label: 'Volume cells', detail: 'Accepted proximal CFD mesh' },
    { icon: Waves, value: `${number(proximal.drop, 5)} Pa`, label: 'Pressure drop', detail: `Computed at prescribed ${proximal.flow} L/min` },
  ]
  return <>
    <section className="hero" id="top" aria-labelledby="hero-title">
      <div className="shell hero-inner">
        <motion.div className="hero-copy" initial={{opacity: 0, y: 14}} animate={{opacity: 1, y: 0}} transition={{duration: .54}}>
          <p className="eyebrow hero-kicker"><span className="kicker-line" /> RSBVP science exhibition</p>
          <h1 id="hero-title">Inside the<br />human <em>airway.</em></h1>
          <p className="hero-description">Rotate a CT-derived airway, compare airflow through normal and narrowed models, and see how we check the results.</p>
          <div className="hero-actions">
            <a href="#cfd-lab" className="button primary">Explore the research</a>
            <button type="button" className="button secondary" onClick={present}><Play size={16} fill="currentColor" /> Start guided presentation</button>
          </div>
        </motion.div>
        <figure className="hero-visual">
          <AirwayViewer hero model="full" />
          <figcaption><span><span className="status-dot" /> CT-derived airway surface</span><a href="#anatomy">Open anatomy explorer</a></figcaption>
        </figure>
      </div>
    </section>
    <div className="achievement-strip" aria-label="Verified research results">
      <div className="shell achievements">
        {achievements.map(({ icon: Icon, label, value, detail }) => <div className="achievement" key={label}>
          <div className="achievement-icon"><Icon size={21} aria-hidden="true" /></div>
          <div><strong>{value}</strong><span>{label}</span><p>{detail}</p></div>
        </div>)}
      </div>
    </div>
  </>
}

function Section({ id, kicker, title, intro, children, className = '' }: {
  id: string; kicker: string; title: string; intro?: string; children: ReactNode; className?: string
}) {
  return <section id={id} className={`section ${className}`} aria-labelledby={`${id}-title`}>
    <div className="shell">
      <div className="section-heading">
        <p className="eyebrow"><span className="kicker-line" /> {kicker}</p>
        <h2 id={`${id}-title`}>{title}</h2>
        {intro && <p>{intro}</p>}
      </div>
      {children}
    </div>
  </section>
}

function FlowSchematic() {
  return <figure className="schematic">
    <div className="schematic-heading"><Wind size={19} /> Same prescribed flow</div>
    <div className="schematic-row"><span>Open lumen</span><div className="duct duct-open"><i /><i /><i /></div></div>
    <div className="schematic-row"><span>Narrowed lumen</span><div className="duct duct-narrow"><i /><i /><i /></div></div>
    <figcaption>{flowSchematic.caption}</figcaption>
  </figure>
}

function Problem() {
  return <Section id="problem" kicker="The research question" title="What changes when the airway narrows?" className="problem-section">
    <div className="problem-grid">
      <div className="prose">
        <p>The trachea carries air toward the lungs. At the carina it divides into two main bronchi, which branch through the lungs.</p>
        <p>At the same flow rate, a smaller opening raises the mean speed through that opening. Its shape and length can also change pressure loss and downstream flow.</p>
        <p>Computational fluid dynamics (CFD) lets researchers vary one feature at a time while holding the flow conditions fixed.</p>
      </div>
      <FlowSchematic />
    </div>
  </Section>
}

function Anatomy() {
  const [model, setModel] = useState<'full' | 'proximal'>('full')
  return <Section id="anatomy" kicker="Anatomy explorer" title="From a trachea to a tree."
    intro="Rotate the airway, follow the branching anatomy, then switch to the shorter domain used for the accepted CFD study." className="anatomy-section">
    <div className="anatomy-grid">
      <AirwayViewer key={model} model={model} />
      <aside className="anatomy-aside">
        <div className="model-switch" aria-label="Airway model">
          <button type="button" aria-pressed={model === 'full'} onClick={() => setModel('full')}>Full reconstruction</button>
          <button type="button" aria-pressed={model === 'proximal'} onClick={() => setModel('proximal')}>Proximal CFD domain</button>
        </div>
        {model === 'full' ? <>
          <h3>CT-derived lumen</h3>
          <p>The repaired Phase 5 surface follows the AeroPath airway annotation. Phase 6’s later intersection audit established why a smaller solver domain needed separate preparation.</p>
          <dl><div><dt>Surface triangles</dt><dd>{number(anatomy.triangles, 0)}</dd></div><div><dt>CT voxel spacing</dt><dd>{anatomy.spacing}</dd></div></dl>
        </> : <>
          <h3>Three capped openings</h3>
          <p>The Phase 6 domain retains the trachea, carina and both proximal main bronchi. Farther branches were removed before meshing.</p>
          <dl><div><dt>Tracheal inlets</dt><dd>{proximal.inlets}</dd></div><div><dt>Bronchial outlets</dt><dd>{proximal.outlets}</dd></div><div><dt>Accepted volume cells</dt><dd>{number(proximal.cells, 0)}</dd></div></dl>
        </>}
        <ReportLink phase={model === 'full' ? 5 : 6} />
      </aside>
    </div>
  </Section>
}

const stepIcons = [ScanLine, Layers3, Box, SlidersHorizontal, Binary, Wind, Activity, Microscope, CircleCheck]
function Pipeline() {
  const [step, selectStep] = useState(0)
  const [title, tool, description] = pipeline[step]
  const figure = step === 4 ? 'phase2-mesh.png' : step >= 7 ? 'phase6-fields.png' : null
  return <div className="pipeline-grid">
    <ol className="pipeline-list">
      {pipeline.map(([label], index) => {
        const Icon = stepIcons[index]
        return <li key={label}><button type="button" aria-pressed={step === index} onClick={() => selectStep(index)}>
          <span className="step-icon"><Icon size={17} /></span><span>{label}</span>
        </button></li>
      })}
    </ol>
    <div className="pipeline-panel">
      <motion.div key={step} initial={{opacity: .35}} animate={{opacity: 1}} transition={{duration: .3}}>
        <div className="pipeline-visual">{figure
          ? <img src={asset(figure)} loading="lazy" alt={step === 4 ? 'Actual synthetic Phase 2 mesh' : 'Actual Phase 6 pressure and velocity fields'} />
          : <AirwayStill model={step >= 3 ? 'proximal' : 'full'} />}</div>
        <div className="pipeline-copy" aria-live="polite">
          <p className="eyebrow">{tool}</p><h3>{title}</h3><p>{description}</p>
          <small>{step === 4 ? 'Figure from synthetic Phase 2' : step >= 7 ? 'Recorded Phase 6 fields' : step >= 3 ? 'Phase 6 prepared surface' : 'Phase 5 anatomical reconstruction'}</small>
        </div>
      </motion.div>
    </div>
  </div>
}

function Evidence() {
  const methods = [
    { title: 'Analytical verification', text: `The fine straight-pipe mesh was ${number(benchmarkError, 2)}% above the Hagen–Poiseuille pressure drop.`, phase: 1 as const },
    { title: 'Mesh and input sensitivity', text: 'Phase 4 varied mesh resolution, inlet velocity profile and throat radius. The pressure drop responded to all three. Mesh independence remains unestablished.', phase: 4 as const },
    { title: 'Convergence and conservation', text: `Phase 6 reached the residual limit of 10⁻⁷ at iteration ${proximal.iterations}. The terminal patch fluxes gave a mass imbalance of ${proximal.imbalance.toExponential(2)}%.`, phase: 6 as const },
    { title: 'Physical validation', text: 'Numerical verification checks the solution of the stated model. Physical validation would compare predictions with independent measurements under comparable conditions.', phase: 6 as const },
  ]
  return <div className="evidence-content">
    <div className="evidence-list">
      {methods.map(({title, text, phase}) => <article key={title}>
        <CircleCheck size={21} /><div><h3>{title}</h3><p>{text}</p><ReportLink phase={phase} /></div>
      </article>)}
    </div>
    <aside className="failure-panel">
      <h3>Experiments that failed</h3>
      <div><CircleAlert size={20}/><p><strong>{findings.eccentric.title}</strong>{findings.eccentric.detail}</p></div>
      <div><CircleAlert size={20}/><p><strong>{findings.pilot.title}</strong>{findings.pilot.detail}</p></div>
      <a className="text-link" href={findings.pilot.link} target="_blank" rel="noreferrer"><BookOpen size={15} /> Four-outlet pilot report</a>
    </aside>
  </div>
}

function Footer() {
  return <footer className="site-footer" id="credits">
    <div className="shell">
      <div className="footer-grid">
        <div><Brand /><p>Computational airway modelling for the RSBVP science exhibition.</p><p>Research and education exhibit. Clinical claims require independent validation.</p></div>
        <div><h2>Dataset and software</h2>
          <p>{anatomy.creators} (2023). <cite>{anatomy.title}</cite>. Case 01 surfaces adapted for this exhibit.</p>
          <div className="footer-links"><a href={anatomy.doi}>AeroPath dataset DOI</a><a href={anatomy.license}>CC BY 4.0</a>
            <a href={asset('ATTRIBUTION.txt')} target="_blank" rel="noreferrer">Local attribution</a></div>
          <p>3D Slicer, CGAL, Gmsh 4.15.2, OpenFOAM Foundation 14, Python, Three.js and Apache ECharts.</p>
        </div>
        <div><h2>Research references</h2><ul>
          <li><a href="https://doi.org/10.1152/japplphysiol.01063.2006">Brouns et al. · Tracheal stenosis flow dynamics</a></li>
          <li><a href="https://doi.org/10.1016/j.jbiomech.2009.03.035">Mylavarapu et al. · Validation of airway CFD</a></li>
          <li><a href="https://doi.org/10.1371/journal.pone.0207178">Cherobin et al. · CT segmentation sensitivity</a></li>
        </ul><ReportLink phase={6} /></div>
      </div>
      <div className="footer-bottom"><span>RespiraFlow Research Exhibit</span><a href="#top">Back to top</a></div>
    </div>
  </footer>
}

export default function App() {
  const [presenting, setPresenting] = useState(false)
  const present = () => setPresenting(true)
  return <MotionConfig reducedMotion="user">
    <a className="skip-link" href="#main">Skip to content</a>
    <Header present={present} />
    <main id="main" tabIndex={-1}>
      <Hero present={present} />
      <Problem />
      <Anatomy />
      <Section id="cfd-lab" kicker="CFD lab" title="Compare the computed flow." intro="Start with a controlled comparison or open the CT-derived case. Every chart uses recorded simulation results." className="lab-section"><Lab /></Section>
      <Section id="playground" kicker="Experiment playground" title="Change the case you’re viewing." intro="Select a recorded dataset, move between solved cases and compare their values. The controls browse archived results."><Playground /></Section>
      <Section id="pipeline" kicker="Computational pipeline" title="Trace the workflow." intro="Select a step to see how the anatomical reference becomes a checked numerical result." className="pipeline-section"><Pipeline /></Section>
      <Section id="evidence" kicker="Verification and limitations" title="What the evidence supports." intro="The simulations use simplified rigid-wall, steady, incompressible models. The reported numbers apply to the documented geometries and flow conditions."><Evidence /></Section>
      <Section id="next-research" kicker="Future research" title="A starting point for better models." className="future-section">
        <div className="future-copy"><p>Patient-derived geometry makes it possible to ask how anatomical differences affect computed airflow. The next studies can test more complex branching and improve surface preparation.</p>
          <p>Asymmetric narrowing needs further solver investigation. Transient airflow, wall motion and comparisons with independent physiological measurements would extend the evidence.</p></div>
        <button type="button" className="button secondary" onClick={present}><Play size={16} fill="currentColor" /> Start guided presentation</button>
      </Section>
    </main>
    <Footer />
    {presenting && <Presentation onClose={() => setPresenting(false)} />}
  </MotionConfig>
}
