# RespiraFlow --- Project Instructions

**Project type:** Computational physiology / computational fluid
dynamics (CFD)\
**Initial research focus:** Geometry-dependent airflow resistance and
flow redistribution in idealised models of tracheal stenosis\
**Long-term application direction:** A clinician-oriented,
patient-specific airway analysis and computational scenario-comparison
research platform\
**Status:** Research prototype --- not a diagnostic or treatment device

------------------------------------------------------------------------

## 1. Project mission

RespiraFlow aims to investigate how the geometry of a narrowed tracheal
airway affects respiratory airflow, pressure loss, velocity distribution
and estimated flow resistance.

The project should progress from controlled synthetic airway models to
authorised CT-derived anatomy, and only later to supervised clinical
research applications.

The long-term product vision is to help qualified clinicians inspect
airway geometry and review carefully qualified computational airflow
results. It must not claim to diagnose disease, determine clinical
severity, recommend surgery, prescribe treatment or predict individual
outcomes unless those capabilities are separately developed, clinically
validated and appropriately authorised.

**Core principle: scientific validity before product features.**

## 2. Primary research question

How do stenosis cross-sectional area reduction, length and shape affect
pressure drop, estimated flow resistance and velocity distribution under
defined inspiratory flow conditions?

### Initial objectives

1.  Build a reproducible pipeline for idealised tracheal geometries.
2.  Simulate airflow through a reference airway and narrowed variants.
3.  Quantify pressure drop, peak velocity, flow rate and velocity
    profiles.
4.  Investigate the effects of narrowing area, length and shape.
5.  Verify numerical reliability using mesh refinement, solver
    convergence and mass conservation.
6.  Assess sensitivity to uncertain geometry and modelling assumptions.
7.  Compare results with suitable published or canonical benchmarks.
8.  Extend the workflow to permitted CT-derived airway geometry when the
    synthetic pipeline is reliable.

### Candidate research contribution

Investigate how stenosis shape and geometric uncertainty influence
CFD-derived pressure-drop and velocity indicators.

This is a **candidate research direction, not an established novelty
claim**. Conduct a literature audit before claiming novelty. Identify
what prior studies have already tested and narrow the question
accordingly.

## 3. Intended application

The long-term application may provide:

-   3D airway geometry visualization.
-   Quantitative anatomical measurements, such as minimum
    cross-sectional area and narrowing length.
-   CFD-derived pressure and velocity visualizations.
-   Clearly defined flow-resistance estimates.
-   Comparison of clinician-defined hypothetical geometries.
-   Reports containing assumptions, limitations and uncertainty
    information.

The intended users are qualified ENT specialists, pulmonologists, airway
surgeons and biomedical engineering researchers.

### Clinical boundary

-   The prototype is a research tool, not a medical device.
-   Do not label outputs as a diagnosis, clinical severity score or
    treatment recommendation.
-   Do not infer patient outcomes from unvalidated simulations.
-   CT anatomy alone is not validation of airflow predictions.
-   Clinical use requires appropriate institutional oversight,
    independent validation, clinical expertise and any applicable
    regulatory review.
-   Use only medical data whose access terms permit the intended work.
    Follow ethics, consent/waiver, privacy and data-use procedures.
-   Never upload identifiable medical images to public services or
    unapproved third-party systems.

## 4. Development phases

### Phase 1 --- Synthetic CFD engine

Start without patient data.

-   Create a simple reference tracheal lumen.
-   Create controlled narrowing variants.
-   Generate and inspect meshes.
-   Configure documented air properties and boundary conditions.
-   Run a baseline simulation.
-   Check convergence and mass conservation.
-   Compare pressure and velocity outputs.

**Exit criterion:** A reproducible baseline and narrowed-airway case
with documented settings and credible numerical checks.

### Phase 2 --- Controlled parameter study

Vary one factor at a time initially:

-   Area reduction.
-   Narrowing length.
-   Symmetric versus eccentric shape.
-   Inlet flow condition.
-   Relevant uncertain model inputs.

Predefine primary outputs. Avoid collecting many metrics without a
scientific reason.

**Exit criterion:** A reproducible results table, plots,
mesh-sensitivity evidence and documented assumptions.

### Phase 3 --- Verification and benchmark comparison

-   Compare representative cases across coarse, medium and fine meshes.
-   Monitor solver residuals and mass conservation.
-   Check sensitivity to boundary conditions and other uncertain inputs.
-   Compare simple cases with canonical benchmarks or sufficiently
    similar published experimental/numerical studies.
-   Record discrepancies and limitations.

**Exit criterion:** Evidence that primary outputs are numerically stable
enough for the stated research question and have an independent
benchmark basis where available.

### Phase 4 --- Public CT anatomy

Only after the synthetic pipeline works:

-   Review dataset descriptions, registration requirements, licences and
    restrictions.
-   Check whether scans include the trachea at adequate resolution.
-   Inspect annotation quality and scan metadata.
-   Use an approved workflow to segment the airway.
-   Preserve original segmentations and document every modification.
-   Treat public airway datasets as anatomy/segmentation resources
    unless confirmed disease labels and relevant measurements are
    explicitly provided.

Potential resources identified in the project blueprint include ATM'22,
AeroPath and EXACT'09. Verify current access terms and exact dataset
contents before use. These resources are not automatically confirmed
tracheal-stenosis cohorts.

### Phase 5 --- Patient-specific research prototype

With an authorised dataset and appropriate supervision:

-   Reconstruct patient-specific airway geometry.
-   Run the previously verified CFD workflow.
-   Quantify geometry and segmentation uncertainty.
-   Compare CFD results with suitable independent flow-related
    measurements where available.
-   Clearly distinguish exploratory outputs from validated findings.

### Phase 6 --- Clinician-facing interface

Build the interface only after the scientific pipeline is dependable.

Possible features:

-   Case and geometry viewer.
-   Anatomical measurements.
-   Pressure and velocity overlays.
-   Comparison of explicitly defined computational scenarios.
-   Downloadable technical report.
-   Visible assumptions, data provenance and uncertainty warnings.

Do not build a polished dashboard before the underlying scientific
workflow works.

## 5. Proposed technical stack

Choose tools based on verified Windows compatibility, reproducibility
and suitability for the selected numerical methods.

  -----------------------------------------------------------------------
  Area                    Candidate tools         Role
  ----------------------- ----------------------- -----------------------
  Programming             Python                  Geometry automation,
                                                  analysis, plotting and
                                                  tests

  CFD                     SimFlow /               Solve fluid-flow
                          OpenFOAM-based workflow equations
                          or another verified     
                          Windows-compatible      
                          solver                  

  Meshing                 SimFlow meshing tools   Computational mesh
                          and/or Gmsh             generation

  Visualization           ParaView                Inspect pressure,
                                                  velocity and flow
                                                  structures

  Medical imaging         3D Slicer               CT viewing and airway
                                                  segmentation

  Development             Cursor and Codex        Code editing,
                                                  implementation
                                                  assistance and review

  Version control         Git and GitHub          Change history,
                                                  collaboration and
                                                  backup
  -----------------------------------------------------------------------

**Tooling rule:** Verify the exact software version, licensing, platform
support, solver availability and limitations before committing to it. Do
not assume that two tools are interchangeable or that a graphical
interface removes the need to understand solver configuration.

The first prototype does not require a GPU, custom sensor, paid
software, neural network or large CT dataset. Benchmark small cases
before scaling up. A modern multi-core CPU, around 16 GB RAM as a
starting point, and sufficient free storage are practical targets;
larger cases may need more resources.

## 6. Scientific modelling rules

1.  State every modelling assumption explicitly.
2.  Define all physical quantities with units.
3.  Record air-property values, temperature assumptions and sources.
4.  Justify inlet and outlet boundary conditions.
5.  State whether the model is steady or transient.
6.  Assess the flow regime; do not assume laminar flow without
    justification.
7.  Treat rigid walls as a simplifying assumption, not a complete
    representation of airway physiology.
8.  Define where pressure is sampled and how pressure drop is
    calculated.
9.  Define the flow-resistance estimate and its units.
10. Define how peak velocity and recirculation are identified.
11. Preserve geometry dimensions and mesh-generation settings.
12. Report numerical limitations and uncertainty.
13. Never use attractive visualizations as a substitute for numerical
    verification.

### Verification versus validation

-   **Verification:** Are the selected equations being solved correctly
    and with adequate numerical stability? Examples include
    mesh/time-step checks, conservation and solver convergence.
-   **Validation:** Do the model and assumptions represent reality
    adequately for the intended question? This requires suitable
    independent measurements or benchmarks.

A CT scan provides geometry; it does not by itself validate airflow
predictions.

## 7. Software architecture principles

Keep scientific computation separate from the user interface.

Suggested high-level structure:

``` text
RespiraFlow/
├── docs/
│   ├── research-question.md
│   ├── modelling-assumptions.md
│   └── data-provenance.md
├── geometry/
│   ├── synthetic/
│   └── patient_specific/
├── cfd/
│   ├── cases/
│   ├── configuration/
│   └── scripts/
├── analysis/
│   ├── pressure/
│   ├── velocity/
│   └── resistance/
├── validation/
│   ├── benchmarks/
│   ├── mesh_convergence/
│   └── sensitivity/
├── backend/
├── frontend/
├── tests/
├── results/
├── .gitignore
└── README.md
```

This is a starting structure, not a requirement to create every folder
immediately. Add modules when they are needed.

### Separation of concerns

-   `geometry`: create, import and inspect airway geometry.
-   `cfd`: configure and run solver cases.
-   `analysis`: calculate and summarize scientific outputs.
-   `validation`: benchmark, convergence and sensitivity checks.
-   `backend`: coordinate application workflows.
-   `frontend`: display outputs and reports.
-   `tests`: automated software and numerical checks.
-   `results`: generated outputs; large or sensitive data should not be
    committed to Git.

## 8. AI coding-agent workflow: Astra and Sol

Use the available agents as assistants, not as authorities on scientific
truth.

### Astra --- complex reasoning and review

Assign tasks such as:

-   Research-question refinement.
-   Architecture proposals.
-   Mathematical and numerical-method reviews.
-   Complex debugging.
-   Review of boundary conditions and assumptions.
-   Independent review of scientific analysis.

### Sol --- implementation and routine engineering

Assign tasks such as:

-   Implementing a clearly specified module.
-   Writing unit tests.
-   Routine bug fixes.
-   Refactoring.
-   Documentation.
-   Integration tasks.

These are workflow preferences, not claims that either model is
incapable of other tasks. Choose based on actual model availability and
performance.

### Agent operating rules

1.  Both agents must read this file and the relevant project
    documentation before making changes.
2.  Give each task a clear scope, inputs, expected outputs and
    acceptance tests.
3.  Do not let agents edit the same files concurrently without
    coordination.
4.  Ask agents to explain assumptions and cite technical sources for
    scientific claims.
5.  Never accept invented physiological parameters, benchmark results or
    citations.
6.  Require tests for code changes.
7.  Require a human review of scientific assumptions and numerical
    outputs.
8.  Agents must not silently change the research question or modelling
    assumptions.
9.  Record significant decisions in project documentation.
10. Do not expose patient data or credentials in prompts, logs or public
    repositories.

## 9. Git workflow

Use Git from the beginning.

-   `main`: stable, reviewed work.
-   `dev`: integrated development.
-   Feature branches: isolated implementation tasks.

Suggested commit pattern:

``` text
feat: add synthetic airway geometry generator
test: add geometry validation tests
fix: correct pressure sampling calculation
docs: record inlet boundary assumptions
```

Before merging:

-   Review the diff.
-   Run relevant tests.
-   Check generated outputs.
-   Confirm scientific assumptions have not changed unintentionally.
-   Record any change to solver settings or numerical methods.

Do not commit patient-identifiable data, credentials, large raw CT
scans, large simulation outputs or generated files that should be stored
separately. Configure `.gitignore` accordingly. Use appropriate access
controls for restricted research data.

## 10. Testing and acceptance criteria

A feature is not complete merely because it runs.

### Software checks

-   Valid inputs and clear errors for invalid inputs.
-   Units and data formats are explicit.
-   Automated tests cover key calculations.
-   Results are reproducible from recorded inputs.
-   Logs identify software and solver versions.

### Scientific checks

-   Geometry dimensions are checked.
-   Mesh quality is inspected.
-   Solver convergence is assessed.
-   Mass conservation is checked.
-   Primary outputs are compared across mesh resolutions.
-   Boundary-condition sensitivity is investigated.
-   Benchmarks are used where suitable.
-   Limitations are reported.

### First milestone

Build one normal idealised trachea and one narrowed idealised trachea.
Run both, demonstrate mass conservation and mesh sensitivity checks, and
compare pressure drop and velocity fields.

Do not move to large CT datasets or clinical collaborators until this
small case is dependable.

## 11. Research integrity and reporting

-   Maintain a literature review and novelty matrix.
-   Distinguish measured, computed, assumed and inferred quantities.
-   Keep a record of geometry parameters, boundary conditions, mesh
    settings and solver configuration for every run.
-   Report failed experiments and limitations where relevant.
-   Do not cherry-pick simulation cases.
-   Do not claim clinical usefulness without appropriate evaluation.
-   Do not claim novelty until the literature audit supports it.
-   Use appropriate citations for datasets, methods and prior work.

## 12. Immediate next actions

1.  Confirm the Windows development environment and software versions.
2.  Create the Git repository.
3.  Add this file as `PROJECT_INSTRUCTIONS.md`.
4.  Create a concise README and `.gitignore`.
5.  Set up Python and a reproducible project environment.
6.  Confirm the chosen CFD solver and its Windows workflow.
7.  Create the smallest synthetic airway geometry.
8.  Generate a mesh and run a simple baseline case.
9.  Add numerical checks before expanding the model.

------------------------------------------------------------------------

## Definition of success

The first success is a small, reproducible and numerically checked CFD
experiment---not a polished interface.

The research success is a defensible answer to a focused question about
airway geometry and airflow, supported by verification and appropriate
benchmark comparison.

The product success is a usable, uncertainty-aware research prototype
that clinicians can evaluate with qualified supervision. Clinical
deployment is a separate, much higher bar.

**RespiraFlow principle: build carefully, measure honestly, validate
independently.**
