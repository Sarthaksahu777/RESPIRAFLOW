import { useEffect, useRef, useState, type ReactNode } from 'react'
import { MotionConfig, motion } from 'motion/react'
import {
  Activity, ArrowDownRight, BookOpen, CircleAlert, Menu, Play, Wind, X,
} from 'lucide-react'
import { AirwayViewer } from './components/AirwayViewer'
import { Lab, Playground, ReportLink } from './components/Experiments'
import { Presentation, type Chapter } from './components/Presentation'
import { CaseStudy } from './components/CaseStudy'
import { Case03 } from './components/Case03'
import { AirwayExplorer } from './components/AirwayExplorer'
import { ResearchResults, type Question } from './components/ResearchResults'
import { NumericalEvidence } from './components/NumericalEvidence'
import { ResearchJourney } from './components/ResearchJourney'
import { ComparisonExplorer, EvidenceMatrix } from './components/Evidence'
import { Pipeline } from './components/Pipeline'
import { anatomy, asset, findings, number, proximal } from './data/projectData'
import { caseAsset, coreAsset, fetchResearch, type AirwayCase, type ResearchCatalog } from './data/researchCore'

const nav = [
  { id: 'problem', label: 'Research journey' }, { id: 'explorer', label: 'Airway explorer' },
  { id: 'case03', label: 'CFD laboratory' }, { id: 'recorded-research', label: 'Research results' },
]

const researchQuestion = 'How does airway narrowing and geometry affect airflow distribution and pressure losses?'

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

function Hero({ onSimulate }: { onSimulate: () => void }) {
  return <section className="hero" id="top" aria-labelledby="hero-title">
      <div className="shell hero-inner">
        <motion.div className="hero-copy" initial={{opacity: 0, y: 14}} animate={{opacity: 1, y: 0}} transition={{duration: .54}}>
          <p className="eyebrow hero-kicker"><span className="kicker-line" /> Airway research prototype</p>
          <h1 id="hero-title">Beyond airway anatomy. <em>Into airflow.</em></h1>
          <p className="hero-description"><strong>CT shows airway anatomy. RespiraFlow explores how airway geometry influences airflow.</strong></p>
          <p className="hero-explanation">We build 3D airways from CT annotations and simulate air moving through them. Explore where air speeds up, loses pressure and divides between branches.</p>
          <p className="hero-question">{researchQuestion}</p>
          <div className="hero-actions">
            <a href="#case03" className="button primary" onClick={onSimulate}>Explore the simulation <ArrowDownRight size={17} /></a>
            <a href="#problem" className="button secondary">Understand the research</a>
          </div>
        </motion.div>
        <figure className="hero-visual">
          <AirwayViewer hero model="full" researchSurface={{ id: '03', modelUrl: caseAsset('03', 'full.glb'), stillUrl: caseAsset('03', 'full.png') }} />
          <figcaption><span>Case 03 · 3D airway from a CT annotation</span><a href="#explorer">Inspect anatomy</a></figcaption>
        </figure>
      </div>
    </section>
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

function Anatomy({ present }: { present: () => void }) {
  const [model, setModel] = useState<'full' | 'proximal'>('full')
  return <Section id="anatomy" kicker="Anatomy explorer" title="AeroPath Case 01"
    intro="Explore the original CT, reveal the airway annotation and follow the same case into 3D." className="anatomy-section">
    <CaseStudy />
    <div className="matrix-heading"><h3>From full reconstruction to CFD domain</h3></div>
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
    <PresentationLink onClick={present} />
  </Section>
}

function RecordedFailures() {
  return <aside className="failure-panel">
    <h3>Experiments that failed</h3>
    <div><CircleAlert size={20}/><p><strong>{findings.eccentric.title}</strong>{findings.eccentric.detail}</p></div>
    <div><CircleAlert size={20}/><p><strong>{findings.pilot.title}</strong>{findings.pilot.detail}</p></div>
    <div className="exhibit-links"><ReportLink phase={3} /><ReportLink phase={4} />
      <a className="text-link" href={findings.pilot.link} target="_blank" rel="noreferrer"><BookOpen size={15} /> Four-outlet pilot report</a>
    </div>
  </aside>
}

function PresentationLink({ onClick }: { onClick: () => void }) {
  return <div className="section-presentation"><button type="button" className="button secondary" onClick={onClick}>
    <Play size={15} fill="currentColor" /> Return to guided presentation
  </button></div>
}

function ResearchPackage({ catalog, pending, present }: { catalog?: ResearchCatalog; pending: ReactNode; present: () => void }) {
  const [externalScreen, setExternalScreen] = useState<boolean>()
  useEffect(() => {
    const controller = new AbortController()
    fetch(asset('research/evidence.json'), {signal: controller.signal})
      .then(response => response.ok ? response.json() : Promise.reject(new Error('Research evidence unavailable')))
      .then((data: { benchmark_openfoam_screen: boolean }) => setExternalScreen(data.benchmark_openfoam_screen))
      .catch(() => {})
    return () => controller.abort()
  }, [])
  return <Section id="research-package" kicker="Scientific insight" title="What the numerical evidence supports"
    intro="These simulations describe airflow in the models under specified conditions. Patient breathing and diagnosis require independent validation.">
    {catalog ? <NumericalEvidence catalog={catalog} /> : pending}
    <div className="research-evidence">
      <article><h3>Numerical verification</h3><p>Case 03 passed mesh, solver and flux checks. Static pressure drop still changed from fine to refined, and total loss was non-monotonic across the three resolutions.</p></article>
      <article><h3>External numerical benchmark</h3><p>The Bates Case B dataset supplies a separate computational reference at 30 L/min.
        {externalScreen === true && ' The OpenFOAM screen compares sampled speeds with digitized published profiles.'}
        {externalScreen === false && ' The published comparison is available. The OpenFOAM screen has unresolved verification checks.'}
        {' '}<a href="https://doi.org/10.1016/j.dib.2016.11.091">Bates et al.</a></p></article>
      <article><h3>Physical validation</h3><p>Mylavarapu and colleagues measured pressure and velocity in a separate upper-airway replica. No matched physical pressure or flow data are available for Case 03.</p></article>
    </div>
    <details className="research-more"><summary>What remains uncertain</summary>
      <ul className="research-limits">
        <li>Mesh independence and formal grid convergence remain unresolved.</li>
        <li>Steady particle paths follow the calculated velocity field. They cannot show transient breathing.</li>
        <li>The wall shear estimate is a first-cell gradient proxy on an unlayered tetrahedral mesh.</li>
        <li>The eccentric 9 L/min run failed convergence. The 10, 20 and 30 mm narrowing designs were geometrically infeasible.</li>
        <li>Differences in geometry, segmentation and cut locations limit interpretation of the two reconstructed cases. The study cannot establish patient-level or population-level conclusions.</li>
      </ul>
    </details>
    <div className="case03-figures">
      <a className="button primary" href={asset('research/science-fair-poster.pdf')}>Science-fair poster (PDF)</a>
      <a className="button secondary" href={asset('research/exhibition-presentation.pdf')}>Five-minute presentation (PDF)</a>
      <a className="button secondary" href={asset('research/case03-boundary-sensitivity.png')}>Boundary sensitivity figure</a>
      <a className="button secondary" href={asset('research/benchmark-velocity-profiles.png')}>Bates profile comparison</a>
      <a className="button secondary" href={asset('research/research-report.md')}>Research report</a>
    </div>
    <PresentationLink onClick={present} />
  </Section>
}

function Footer() {
  return <footer className="site-footer" id="credits">
    <div className="shell">
      <div className="footer-grid">
        <div><Brand /><p>Computational airway modelling for the RSBVP science exhibition.</p><p>Research and education exhibit. Clinical claims require independent validation.</p></div>
        <div><h2>Dataset and software</h2>
          <p>{anatomy.creators} (2023). <cite>{anatomy.title}</cite>. Case 01, 02 and 03 slices and surfaces adapted for this exhibit.</p>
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
      <div className="footer-bottom"><span>RespiraFlow Research Exhibit</span><a href="#comparisons">Earlier comparisons</a>
        <a href="#evidence">Evidence archive</a><a href="#research-package">Research package</a><a href="#top">Back to top</a></div>
    </div>
  </footer>
}

export default function App() {
  const [presenting, setPresenting] = useState(false)
  const [chapter, setChapter] = useState<Chapter>()
  const [labLaunch, setLabLaunch] = useState(0)
  const [comparisonLaunch, setComparisonLaunch] = useState<{ revision: number; question: Question }>({ revision: 0, question: 'severity' })
  const [selectedCase, setSelectedCase] = useState<AirwayCase>('03')
  const [simulationLaunch, setSimulationLaunch] = useState(0)
  const [anatomyLaunch, setAnatomyLaunch] = useState<{ revision: number; view: 'ct' | 'domain' }>({ revision: 0, view: 'domain' })
  const [catalog, setCatalog] = useState<ResearchCatalog>()
  const [catalogError, setCatalogError] = useState(false)
  useEffect(() => {
    const controller = new AbortController()
    fetchResearch<ResearchCatalog>(coreAsset('catalog.json'), controller.signal).then(setCatalog)
      .catch(() => { if (!controller.signal.aborted) setCatalogError(true) })
    return () => controller.abort()
  }, [])
  const pending = <p role="status">{catalogError ? 'The local research catalog could not be loaded.' : 'Loading recorded research data…'}</p>
  function present(start: Chapter = 'problem') {
    setChapter(current => current ?? start)
    setPresenting(true)
  }
  function launchSimulation() {
    setSelectedCase('03')
    setSimulationLaunch(current => current + 1)
  }

  return <MotionConfig reducedMotion="user">
    <a className="skip-link" href="#main">Skip to content</a>
    <Header present={() => present()} />
    <main id="main" tabIndex={-1}>
      <Hero onSimulate={launchSimulation} />
      <Section id="problem" kicker="From scan to evidence" title="Follow the research journey"
        intro="Start with the shape of an airway, then follow the evidence from the scan to a testable comparison." className="core-section-shell">
        <ResearchJourney catalog={catalog} onExplore={stage => {
          if (stage < 2) {
            setSelectedCase('03')
            setAnatomyLaunch(current => ({ revision: current.revision + 1, view: stage === 0 ? 'ct' : 'domain' }))
          }
          if (stage === 2) launchSimulation()
        }} />
        <a className="text-link archive-link" href="#pipeline">See the detailed research method</a>
      </Section>
      <Section id="explorer" kicker="Anatomy" title="Airway explorer"
        intro="Find the labelled airway on the scan, rotate the 3D reconstruction, then see which part is used to calculate airflow." className="core-section-shell">
        {catalog ? <AirwayExplorer key={anatomyLaunch.revision} initialView={anatomyLaunch.view}
          catalog={catalog} id={selectedCase} onCaseChange={setSelectedCase} /> : pending}
        <a className="text-link archive-link" href="#anatomy">Explore the Case 01 archive</a>
        <PresentationLink onClick={() => present('anatomy')} />
      </Section>
      <Section id="case03" kicker="Follow the air" title="CFD laboratory"
        intro="Start with one reconstructed airway. Look for where air speeds up or pressure falls, then trace how flow divides at the fork." className="core-section-shell">
        {catalog ? <Case03 key={`${selectedCase}-${simulationLaunch}`} initialMode={simulationLaunch ? 'speed' : 'geometry'}
          catalog={catalog} id={selectedCase} onCaseChange={setSelectedCase} /> : pending}
        <PresentationLink onClick={() => present('results')} />
      </Section>
      <Section id="recorded-research" kicker="Compare at the same flow" title="Research results"
        intro="Compare airway shapes at matched inlet flows and see what the calculated fields add to the geometry." className="core-section-shell">
        {catalog ? <ResearchResults key={comparisonLaunch.revision} catalog={catalog} initialQuestion={comparisonLaunch.question} /> : pending}
        <PresentationLink onClick={() => present('experiments')} />
      </Section>
      <ResearchPackage catalog={catalog} pending={pending} present={() => present('verification')} />
      <Section id="pipeline" kicker="Computational pipeline" title="How RespiraFlow works"
        intro="Follow nine stages from the recorded CT through segmentation, meshing, simulation and scientific checks." className="pipeline-section">
        <Pipeline /><PresentationLink onClick={() => present('pipeline')} />
      </Section>
      <Anatomy present={() => present('anatomy')} />
      <Section id="comparisons" kicker="Comparison explorer" title="Compare geometry, flow and reliability"
        intro="Switch between controlled experiments, anatomical references and numerical checks.">
        <ComparisonExplorer />
        <PresentationLink onClick={() => present('experiments')} />
      </Section>
      <Section id="evidence" kicker="Verification and limitations" title="Scientific Analysis & Evidence"
        intro="How do we know the model produces credible results? Start with a known solution, test its sensitivity and inspect how the CT-derived case passed its numerical checks." className="lab-section">
        <div id="cfd-lab" className="matrix-heading"><h3>CFD lab</h3>
          <p>Explore the analytical benchmark, controlled tests, sensitivity studies and converged CT-derived case.</p>
          <button type="button" className="button secondary lab-case-link" onClick={() => setLabLaunch(current => current + 1)}>
            <Activity size={16} /> Show the Phase 6 CFD case
          </button>
        </div>
        <Lab key={labLaunch} initialTab={labLaunch ? 'case' : 'pipe'} />
        <EvidenceMatrix />
        <RecordedFailures />
        <PresentationLink onClick={() => present('verification')} />
      </Section>
      <Section id="playground" kicker="Experiment playground" title="Change the case you’re viewing." intro="Select a recorded dataset, move between solved cases and compare their values. The controls browse archived results.">
        <Playground /><PresentationLink onClick={() => present('experiments')} />
      </Section>
      <Section id="next-research" kicker="Future research" title="A starting point for better models." className="future-section">
        <div className="future-copy"><p>Patient-derived geometry makes it possible to ask how anatomical differences affect computed airflow. The next studies can test more complex branching and improve surface preparation.</p>
          <p>Asymmetric narrowing needs further solver investigation. Transient airflow, wall motion and comparisons with independent physiological measurements would extend the evidence.</p></div>
        <PresentationLink onClick={() => present('future')} />
      </Section>
    </main>
    <Footer />
    {presenting && chapter && <Presentation chapter={chapter} catalog={catalog} onChapter={setChapter} onClose={() => setPresenting(false)}
      onExplore={(id, stage) => {
        if (stage === 'results') launchSimulation()
        if (stage === 'anatomy') {
          setSelectedCase('03')
          setAnatomyLaunch(current => ({ revision: current.revision + 1, view: 'ct' }))
        }
        if (id === 'recorded-research') setComparisonLaunch(current => ({ revision: current.revision + 1,
          question: stage === 'shape' ? 'shape' : stage === 'multicase' ? 'anatomy' : 'severity' }))
        setPresenting(false)
        requestAnimationFrame(() => {
          history.replaceState(null, '', `#${id}`)
          const target = document.getElementById(id)
          const heading = target?.querySelector<HTMLElement>('h2, h3')
          if (heading) {
            heading.tabIndex = -1
            heading.focus({ preventScroll: true })
          }
          target?.scrollIntoView()
        })
      }} />}
  </MotionConfig>
}
