# RespiraFlow — Project Instructions

**Working title:** RespiraFlow: An Uncertainty-Aware Computational Framework for Patient-Specific Airway Flow Analysis  
**Project type:** Computational physiology, biomedical engineering and computational fluid dynamics (CFD)  
**Initial disease focus:** Tracheal stenosis  
**Research status:** Research prototype; not a diagnostic or treatment device  
**Development environment:** Windows, Cursor, Git and GitHub. Do not assume Ubuntu or WSL is available or required.

---

## 1. Project mission

RespiraFlow aims to develop a reproducible computational framework for investigating how normal and narrowed tracheal geometries affect respiratory airflow, and how uncertainty in reconstructed geometry and computational assumptions affects the reliability of predicted aerodynamic measurements.

The project combines three areas:

1. **Medical imaging:** reconstructing the airway lumen from suitable CT data.
2. **Fluid mechanics:** modelling airflow and pressure changes through the airway.
3. **Computational science:** generating meshes, solving the governing equations, analysing results and quantifying uncertainty.

The project must progress from simple analytical and synthetic benchmarks to realistic CT-derived anatomy. Patient-specific research and a clinician-evaluable application are later stages, not starting requirements.

**Core principle: establish scientific reliability before adding product features.**

## 2. Project aim

To develop and verify a reproducible computational framework for analysing airflow through normal and stenotic tracheal geometries, and to investigate how geometric and modelling uncertainty affects the reliability of predicted aerodynamic measurements.

## 3. Research questions

### Primary research question

How do tracheal stenosis geometry and uncertainty in airway reconstruction and computational modelling influence predicted airflow characteristics, particularly pressure drop, estimated flow resistance and velocity distribution?

### Supporting questions

1. How does reduction in tracheal cross-sectional area affect pressure drop and peak airflow velocity under defined flow conditions?
2. How do stenosis length and shape affect airflow when other conditions are controlled?
3. How sensitive are CFD outputs to plausible changes in reconstructed airway geometry?
4. How does mesh resolution affect the stability of calculated aerodynamic indicators?
5. How sensitive are results to plausible inlet/outlet boundary conditions and physical modelling assumptions?
6. Which outputs remain comparatively robust, and which are highly sensitive to these choices?

## 4. Research positioning and novelty rules

CFD analysis of tracheal and laryngotracheal stenosis is an established research area. Published work has already examined idealised stenosis, stenosis length and location, patient-specific airway models, pressure drop, velocity, resistance and clinical correlations.

Therefore:

- Do not claim that CFD analysis of tracheal stenosis is itself novel.
- Area, length, shape and flow-condition experiments are foundational studies and useful reproduction/benchmarking work; they are not automatically novel contributions.
- The proposed focus on geometry and modelling uncertainty is a **candidate research direction**, not a verified literature gap.
- Maintain a literature matrix comparing geometry, cohort, segmentation, solver, boundary conditions, flow assumptions, outputs, verification, validation and limitations.
- Narrow or change the research question if a systematic literature audit finds that the proposed contribution has already been adequately addressed.
- Clearly distinguish reproduction of published findings from genuinely new experiments or conclusions.

## 5. Intended application and users

The long-term vision is a patient-specific airway analysis research platform that could eventually be evaluated by qualified ENT specialists, pulmonologists, airway surgeons and biomedical engineering researchers.

Potential capabilities, only after the corresponding scientific workflow is established, include:

- Import and review of appropriately authorised airway geometry.
- Three-dimensional airway visualisation.
- Anatomical measurements such as minimum cross-sectional area, stenosis location, length and geometric asymmetry.
- CFD-derived pressure and velocity visualisation.
- Clearly defined pressure-drop and flow-resistance estimates.
- Comparison of explicitly specified hypothetical geometries or computational scenarios.
- Reports that show inputs, provenance, solver settings, assumptions, limitations and uncertainty/sensitivity information.

### What the application is not

The prototype must not claim to diagnose a patient, assign a validated clinical severity score, recommend surgery, prescribe treatment, predict an individual outcome or replace clinical judgement. A scenario comparison is a computational comparison, not an automatic treatment recommendation.

Any eventual clinical use would require appropriate institutional oversight, independent validation, specialist evaluation and applicable regulatory review.

## 6. Scientific workflow and development phases

Follow the detailed sequential plan in `RespiraFlow_PHASE_PLAN.md`. The high-level sequence is:

0. Project and environment setup.
1. Straight-pipe analytical/CFD benchmark.
2. First idealised normal-versus-stenosis comparison.
3. Controlled geometry experiments, with literature reproduction distinguished from new work.
4. Numerical verification, benchmark comparison and uncertainty/sensitivity analysis.
5. CT-to-airway reconstruction proof of concept using permitted anatomy data.
6. Supervised patient-specific research with suitable independent measurements where available.
7. Clinician-evaluable research application around verified capabilities.
8. Research communication and final novelty audit.

Do not skip ahead. Each block must be completed end-to-end, checked, documented and accepted before the next begins.

## 7. Core physical model and modelling rules

The first CFD models may use incompressible Newtonian airflow and rigid no-slip walls when those assumptions are justified for the chosen benchmark and conditions. These are simplifying assumptions, not complete representations of respiratory physiology.

Incompressible continuity:

\[
\nabla \cdot \mathbf{u}=0
\]

Incompressible Newtonian momentum equation:

\[
\rho\left(\frac{\partial\mathbf{u}}{\partial t}+\mathbf{u}\cdot\nabla\mathbf{u}\right)=-\nabla p+\mu\nabla^2\mathbf{u}+\mathbf{f}
\]

Where `u` is velocity, `rho` is density, `p` is pressure, `mu` is dynamic viscosity and `f` is a body-force term if included.

### Required modelling discipline

1. State every assumption and its reason.
2. Record units for every physical quantity.
3. Record air-property values, temperature assumptions and their sources.
4. Define inlet and outlet boundary conditions and explain the physical scenario they represent.
5. State whether the case is steady or transient.
6. Calculate Reynolds number and assess whether laminar, transitional or turbulent treatment is justified; do not assume laminar flow without checking.
7. Treat rigid walls as a first-stage simplification. Wall motion and fluid–structure interaction are advanced extensions, not default requirements.
8. Define pressure-sampling locations and the exact pressure-drop calculation.
9. Define flow rate and the resistance estimate, including units. A simple `R = ΔP/Q` estimate must be interpreted under its stated flow conditions; complex flow may not behave like a constant linear resistance.
10. Define how peak velocity, velocity profiles and recirculation are measured.
11. Preserve physical scale and geometry dimensions through every conversion.
12. Do not select solver models, discretisation schemes or turbulence models solely because an agent suggests them. Justify and document the choice.
13. Never treat attractive streamlines or colour maps as evidence of numerical correctness.

### Primary outcomes

Prioritise:

- Pressure drop across clearly defined sections.
- Estimated flow resistance, with definition and units.
- Peak velocity in a defined region.
- Velocity distribution across selected cross-sections.

Potential secondary outcomes include flow separation/recirculation, wall shear stress and pressure recovery. Include them only when they answer a defined question and can be computed reliably.

## 8. Verification, validation and uncertainty

These are related but distinct requirements.

**Verification:** determine whether the mathematical model has been implemented and solved correctly. Examples include mesh refinement, solver convergence, conservation checks, time-step checks for transient cases and comparison with analytical solutions.

**Validation:** determine whether the model adequately represents the physical system for the intended question. This requires independent physical measurements, suitable experimental benchmarks or other defensible reference data. CT anatomy alone is not validation of predicted airflow.

**Uncertainty/sensitivity analysis:** investigate how changes in uncertain inputs affect outputs. Relevant factors may include segmentation choices, lumen dimensions, surface smoothing, mesh resolution, inlet profiles, flow rate and outlet assumptions.

For representative cases:

- Use coarse, medium and fine meshes and compare preselected primary outputs.
- Check inlet/outlet mass balance and solver convergence.
- Document sampling locations and numerical settings.
- Compare simple cases with an analytical solution where available, such as fully developed laminar pipe flow, and use published or experimental benchmarks where appropriate.
- Vary one uncertainty source at a time initially; use combined uncertainty studies only when the method is understood.
- Define acceptance criteria before judging a result. Do not invent universal thresholds after seeing the results.
- If outputs are not stable enough for the question, improve the model or narrow the claim.

## 9. Data strategy and patient privacy

### Stage A — synthetic geometries

Start with controlled geometries. Do not download large clinical datasets before a simple end-to-end CFD case works.

### Stage B — public anatomy datasets

The original blueprint identified ATM'22, AeroPath and EXACT'09 as possible airway anatomy/segmentation resources. They are not automatically tracheal-stenosis cohorts and may not provide flow or pressure measurements needed for validation. Before use, verify current access requirements, licences, permitted uses, scan coverage, labels, image resolution and redistribution restrictions.

### Stage C — disease-specific clinical data

Use only data obtained through appropriate institutional collaboration, permissions, ethics review and consent/waiver processes as applicable. Follow de-identification, secure storage, access-control and data-use requirements.

Never upload identifiable patient scans, clinical records, credentials or restricted datasets to public repositories, prompts or unapproved external services. Do not commit raw scans, patient identifiers or restricted derived data to GitHub.

## 10. Proposed technical stack

The stack is provisional. Confirm actual platform support, licence, solver availability and numerical capability before depending on a tool.

| Area | Candidate | Purpose |
|---|---|---|
| Programming | Python | Parameter generation, automation, analysis, plots and tests |
| CFD | A verified OpenFOAM-based or other suitable solver workflow | Solve the fluid-flow equations |
| Windows CFD interface | SimFlow or another verified Windows-compatible workflow | Potentially simplify setup and case management; verify exact solver/mesh capabilities and licence first |
| Meshing | Gmsh or solver-compatible meshing tools | Generate computational meshes |
| Visualisation | ParaView | Inspect pressure, velocity and flow structures |
| Medical imaging | 3D Slicer | CT review and airway segmentation |
| Development | Cursor and Codex | Code editing, implementation assistance and review |
| Version control | Git and GitHub | History, collaboration and backup |

Do not install every candidate tool at once. Choose the minimum viable stack for the current phase and benchmark a small case first. A GPU is not required for the initial simple CFD benchmark. Record machine specifications and measure resource use before scaling up.

## 11. Software architecture principles

Keep scientific computation independent from the user interface. Add components only when required by an accepted phase.

Suggested evolving structure:

```text
RespiraFlow/
├── docs/
│   ├── research-protocol.md
│   ├── literature-matrix.md
│   ├── modelling-assumptions.md
│   ├── data-provenance.md
│   └── decisions.md
├── geometry/
│   ├── synthetic/
│   └── ct_reconstruction/
├── meshing/
├── cfd/
│   ├── cases/
│   ├── configuration/
│   └── scripts/
├── analysis/
├── verification/
├── validation/
├── uncertainty/
├── application/       # Only after scientific blocks are accepted
├── tests/
├── reports/
├── .gitignore
└── README.md
```

This is a target structure, not a demand to create every directory immediately.

## 12. Sequential development and coding-agent rules

The user prefers one complete block at a time. Do not split implementation into parallel layers or have multiple agents simultaneously editing the same project files.

Every block follows:

1. **Define:** question, scope, inputs, outputs, assumptions and acceptance criteria.
2. **Build:** implement only what the block requires.
3. **Run:** execute a complete end-to-end example.
4. **Check:** software tests and scientific checks.
5. **Record:** versions, settings, outputs, limitations and decisions.
6. **Accept or fix:** proceed only when exit criteria pass.

### Astra and Sol

Use Astra for complex reasoning, research-method review, architecture discussion, mathematical/numerical review and difficult debugging. Use Sol for clearly scoped implementation, routine fixes, tests, refactoring and documentation. These are workflow preferences, not claims about exclusive model capabilities.

Agent rules:

- Agents must read this file and the current phase specification before working.
- Each task needs a bounded scope, expected outputs and acceptance tests.
- Do not let agents silently change the research question, geometry, boundary conditions or physical assumptions.
- Ask for sources for scientific claims and independently verify them.
- Do not accept invented physiological values, benchmark results, citations or validation claims.
- Require tests and inspect diffs before accepting code.
- Human review is required for scientific assumptions and interpretation.
- Never provide agents with identifiable patient data, credentials or restricted material.

## 13. Git and reproducibility rules

Use Git from the beginning. Keep `main` stable and commit coherent, reviewed units of work. Branching strategy may be introduced when multiple workstreams are genuinely needed; it is not necessary to complicate the initial setup.

Suggested commit messages:

```text
feat: add straight-pipe geometry generator
test: verify flow-rate calculation
docs: record inlet boundary assumptions
fix: correct pressure sampling locations
```

Before committing or merging:

- Review the diff and staged files.
- Run relevant tests.
- Check that no secrets, patient data or restricted datasets are included.
- Confirm solver settings and scientific assumptions have not changed unintentionally.
- Keep large generated results outside Git unless there is a specific reason and they are safe to version.

## 14. Definition of success

**First engineering success:** one reproducible straight-pipe CFD case that is checked against a suitable analytical expectation, with documented solver settings, convergence and mass conservation.

**First airway success:** a controlled normal-versus-stenosis comparison with consistent assumptions, interpretable outputs and numerical checks.

**Research success:** a focused, defensible study of airway geometry and/or uncertainty supported by reproducible methods, verification and appropriate validation evidence. Novelty must be supported by the literature audit.

**Application success:** a research prototype that allows qualified reviewers to inspect geometry and computational results while clearly exposing assumptions, provenance and uncertainty. Clinical deployment is a separate and substantially higher bar.

**RespiraFlow principle: build carefully, measure honestly, verify numerically and validate independently.**
