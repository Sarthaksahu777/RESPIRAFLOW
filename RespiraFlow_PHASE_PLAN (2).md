# RespiraFlow — Sequential Research and Development Phase Plan

**Working title:** An Uncertainty-Aware Computational Framework for Patient-Specific Airway Flow Analysis  
**Research focus:** Tracheal stenosis  
**Working method:** One complete, end-to-end block at a time.  
**Clinical status:** Research prototype only; not a diagnostic or treatment device.

This plan expands the original development sequence to align with the formal project proposal and the literature review. It retains the rule that a phase must be built, run, checked, recorded and accepted before the next phase begins.

---

## How we will work

Every phase follows this cycle:

1. **Define:** Write the exact question, scope, inputs, outputs, assumptions and acceptance criteria.
2. **Build:** Implement only what is required for this block.
3. **Run:** Complete an end-to-end example.
4. **Check:** Run software tests and scientific checks.
5. **Record:** Save versions, settings, outputs, limitations and decisions.
6. **Accept or fix:** Move forward only when the exit criteria pass.

Do not build all geometry first, all CFD second, all analysis third and the interface last as disconnected layers. Instead, finish one useful vertical slice from input through output before expanding it.

Do not start a later phase just because code executes. Results must be interpretable and checked.

## Phase 0 — Project setup and research protocol

**Goal:** Establish a reproducible working environment and an agreed first research protocol.

Tasks:

- Keep the GitHub repository and local Windows project in sync.
- Maintain the project instructions, proposal, overview and this phase plan.
- Confirm Python and Git versions; record software and machine details.
- Select only the minimum tools needed for Phase 1.
- Verify Windows compatibility, licence and required solver features for the chosen CFD workflow before depending on it.
- Create a minimal Python environment and a small test.
- Create the literature matrix and record key prior work.
- Write a short protocol for the straight-pipe benchmark, including dimensions, physical assumptions, boundary conditions, expected outputs and acceptance criteria.
- Check `.gitignore` and confirm no secrets, patient data or large generated files are tracked.

**Deliverables:** Working repository, recorded environment, minimal test, literature matrix and Phase 1 protocol.

**Exit criteria:** Git operations work; Python test passes; software versions are recorded; selected CFD workflow can be launched or its installation path is documented; scope and acceptance criteria for Phase 1 are written.

## Phase 1 — First complete CFD experiment: straight-pipe benchmark

**Goal:** Prove that a complete geometry-to-simulation-to-analysis workflow works on a simple case with a known physical expectation.

This is an engineering and numerical benchmark, not a model of a diseased airway.

Tasks:

- Define a straight cylindrical fluid domain with documented physical dimensions.
- Choose a flow condition for which a suitable analytical comparison is available.
- Generate the geometry and computational mesh.
- Define air properties, inlet, outlet and wall conditions.
- Calculate and record the Reynolds number.
- Select a solver and numerical settings appropriate to the stated flow regime.
- Run the simulation.
- Sample pressure at defined locations and calculate pressure drop.
- Extract flow rate and velocity profile.
- Compare with the appropriate analytical expectation, such as fully developed laminar pipe flow when its assumptions are satisfied.
- Record mesh quality, solver convergence and inlet/outlet mass balance.
- Produce a concise report and reproducible run instructions.

**Deliverable:** One reproducible straight-pipe CFD case, quantitative analysis and benchmark report.

**Exit criteria:** Geometry and units are checked; the case can be rerun from documented settings; convergence and mass conservation are assessed; numerical output is compared with the chosen analytical expectation; discrepancies and limitations are explained. Do not proceed until the case is understood.

## Phase 2 — First airway experiment: normal versus narrowed trachea

**Goal:** Complete the first CFD experiment directly related to the tracheal-stenosis question.

Tasks:

- Create a documented idealised normal tracheal lumen.
- Create one idealised narrowed geometry with a clearly specified area reduction, length and shape.
- Keep other modelling conditions consistent between the comparison cases.
- Generate and inspect meshes.
- Run both cases using justified physical assumptions and boundary conditions.
- Extract pressure drop, flow rate, estimated resistance, peak velocity and selected velocity profiles.
- Visualise pressure and velocity fields without treating images as proof of correctness.
- Explain what the simplified models can and cannot establish.

**Deliverable:** Reproducible normal-versus-stenosis comparison report.

**Exit criteria:** Geometry and dimensions are documented; the comparison changes only the intended geometry; boundary conditions and output definitions are consistent; solver convergence and mass conservation are checked; conclusions remain limited to the idealised computational model.

## Phase 3 — Controlled geometry experiments and literature reproduction

**Goal:** Understand the effects of key geometric factors and establish a reliable baseline against prior research.

The literature already contains studies of stenosis area, length, location, shape and patient-specific airway CFD. These experiments are necessary for learning and benchmarking, but they are not automatically novel.

Complete each sub-phase separately. Do not combine all variables in one large parameter sweep before one-factor experiments are understood.

### Phase 3A — Cross-sectional area reduction

- Vary area reduction while holding other geometric variables fixed.
- Use documented idealised parameter values; do not label arbitrary levels as clinical severity categories.
- Compare pressure drop, peak velocity and flow rate under a defined condition.

**Deliverable:** Results table and plots relating the specified area changes to primary outcomes.

### Phase 3B — Stenosis length

- Vary the narrowed-segment length while holding other parameters fixed.
- Compare pressure loss and selected downstream flow features.

**Deliverable:** Length-sensitivity report.

### Phase 3C — Stenosis shape

- Compare symmetric and eccentric narrowing under matched conditions.
- Define exactly how area, length and reference dimensions are matched.

**Deliverable:** Shape comparison with quantitative and visual results.

### Phase 3D — Flow conditions

- Test a justified set of inlet flow conditions.
- Calculate Reynolds number for each relevant case.
- Reassess whether the chosen flow model remains appropriate.

**Deliverable:** Flow-condition sensitivity report.

### Literature reproduction check

- Select one or more published studies whose geometry, boundary conditions and outputs are sufficiently described.
- Reproduce a limited comparison only where the published information allows a fair comparison.
- Document differences in geometry, solver, assumptions and definitions.
- Do not claim exact replication if important inputs are unavailable.

**Exit criteria for Phase 3:** Each experiment is reproducible; only the intended variable changes; numerical checks are recorded; outputs and units are defined; comparisons with literature are fair and limitations are explicit. Any proposed novel question is logged separately for the literature audit.

## Phase 4 — Numerical verification, benchmark comparison and uncertainty

**Goal:** Establish which computational outputs are numerically stable and how modelling choices affect them.

This is a central research block, not merely a final software check.

Tasks:

### 4.1 Mesh sensitivity

- Select representative straight-pipe and stenosis cases.
- Generate coarse, medium and fine meshes.
- Compare preselected primary outputs across resolutions.
- Inspect mesh quality and refine regions where gradients are expected, while documenting the strategy.

### 4.2 Solver and conservation checks

- Record solver residuals and convergence behaviour.
- Check inlet/outlet mass balance.
- For transient extensions, assess time-step sensitivity and temporal convergence where appropriate.

### 4.3 Boundary-condition sensitivity

- Identify plausible alternative inlet profiles, flow conditions or outlet assumptions.
- Vary one factor at a time initially.
- Report how pressure drop and velocity indicators change.

### 4.4 Synthetic geometry uncertainty

- Perturb selected lumen dimensions within explicitly defined ranges.
- Investigate the effect of surface changes or stenosis dimension uncertainty.
- Record which outputs are sensitive and which remain comparatively robust.

### 4.5 Benchmark comparison

- Use analytical solutions for suitable simple cases.
- Identify published or experimental airway-flow data that are genuinely comparable.
- Do not call a case validated merely because it resembles a published geometry.

**Deliverable:** Numerical verification, benchmark-comparison and uncertainty/sensitivity report.

**Exit criteria:** Numerical behaviour is documented; the stability of primary outputs is understood; uncertainty sources and their effects are reported; benchmark discrepancies are explained. If outputs are too sensitive for the intended claim, correct the setup or narrow the research question before proceeding.

**Terminology:** Verification asks whether the numerical problem is solved correctly. Validation asks whether the model adequately represents the physical system. Uncertainty analysis asks how uncertain inputs affect predicted outputs. These are not interchangeable.

## Phase 5 — CT-to-airway reconstruction proof of concept

**Goal:** Demonstrate that the verified workflow can process one realistic airway geometry from permitted CT anatomy.

Do this only after the synthetic geometry and CFD workflow is sufficiently reliable.

Tasks:

- Review dataset access requirements, licences, terms of use and redistribution restrictions.
- Confirm that the selected scan covers the needed tracheal region and has usable image spacing and quality.
- Check whether the dataset contains only anatomy labels or also relevant disease labels and physiological measurements; do not assume it is a stenosis cohort.
- Inspect the scan in an appropriate medical-imaging tool such as 3D Slicer.
- Segment the airway lumen and review the segmentation manually.
- Preserve the original segmentation and record all edits.
- Record voxel spacing, physical units, threshold choices and reconstruction decisions.
- Generate a three-dimensional surface and prepare a fluid domain suitable for meshing.
- Inspect surface defects and document smoothing or other modifications.
- Generate a mesh and run a carefully scoped simulation using the already verified pipeline.
- Compare plausible segmentation variants if feasible, beginning the CT-specific geometry sensitivity study.

Potential resources from the original blueprint include ATM'22, AeroPath and EXACT'09. Verify current access terms and actual case contents. They are not automatically confirmed tracheal-stenosis cohorts and are not necessarily sources of independent airflow validation data.

**Deliverable:** One permitted CT-derived airway geometry processed through the workflow, accompanied by provenance, reconstruction settings and limitations.

**Exit criteria:** Dataset terms are followed; original files are preserved; physical scale and segmentation are reviewed; geometry conversion is reproducible; simulation assumptions and limitations are explicit. Do not infer a disease label or clinical severity that the dataset does not establish.

## Phase 6 — Patient-specific computational research

**Goal:** Evaluate patient-specific airway analysis under appropriate research governance and supervision.

This phase requires authorised data and qualified clinical/biomedical collaborators. It is not a prerequisite for the first verified prototype.

Tasks:

- Define a focused research protocol and case-selection criteria with collaborators.
- Obtain institutional permissions, ethics review and consent or waiver as applicable.
- Use approved de-identification, storage and access-control procedures.
- Confirm that CT coverage, image quality and available metadata are adequate.
- Identify suitable independent flow-related measurements, experimental data or benchmarks for comparison.
- Reconstruct and review each airway geometry.
- Quantify segmentation and geometric uncertainty.
- Run the verified CFD workflow with prespecified assumptions.
- Compare outputs with independent measurements where available.
- Record missing data, confounders, uncertainty and limitations.
- Obtain qualified review of whether the report is understandable and relevant.

**Deliverable:** Supervised patient-specific computational research evaluation.

**Exit criteria:** Governance and data permissions are appropriate; methods are reproducible; validation evidence is proportionate to the claims. If independent measurements are unavailable, describe outputs as exploratory computational analysis, not clinically validated predictions.

## Phase 7 — Clinician-evaluable research application

**Goal:** Build a usable application around capabilities that have already been scientifically implemented and checked.

Do not build a polished interface before the underlying engine is dependable.

Potential minimum features:

- Import an approved geometry or case package.
- Display the 3D airway and anatomical measurements.
- Run or load a traceable CFD case.
- Display pressure and velocity results with units, scales and legends.
- Compare explicitly defined computational scenarios.
- Present sensitivity or uncertainty information alongside point estimates.
- Generate a report containing input provenance, geometry decisions, boundary conditions, solver settings, outputs, verification evidence and limitations.
- Make clear that outputs are research estimates and not diagnosis or treatment advice.
- Evaluate usability with qualified research/clinical users under supervision.

**Deliverable:** Clinician-evaluable research application prototype.

**Exit criteria:** A reviewer can trace the inputs and settings, understand the output definitions, inspect uncertainty and identify what the application cannot conclude. This does not authorise clinical deployment or medical-device use.

## Phase 8 — Research communication and novelty audit

**Goal:** Produce a defensible scientific report, poster or manuscript.

Tasks:

- Update the literature matrix with the final scope and latest relevant studies.
- Verify whether the proposed uncertainty contribution has already been addressed.
- State clearly which experiments reproduce existing work and which are extensions.
- Document geometry, datasets, permissions, physical assumptions, solver settings and analysis methods.
- Report verification and validation separately.
- Present uncertainty and sensitivity, not only best-case outputs.
- Include negative, failed or inconclusive results where relevant.
- Make code and non-restricted data available where licences permit.
- Obtain supervisor and domain-expert review before making research or clinical claims.

**Deliverable:** Reproducible technical report, poster or manuscript with a defensible novelty statement.

**Exit criteria:** Claims are supported by results and references; limitations are explicit; methods are reproducible; data and software use comply with all applicable terms.

---

## Project-wide rules

1. Scientific correctness comes before features and visual polish.
2. Build one complete vertical block at a time.
3. Never invent physiological values, boundary conditions, benchmark results or citations.
4. Every physical quantity must have explicit units.
5. State and justify model assumptions.
6. Assess the flow regime rather than assuming laminar flow.
7. Record geometry, segmentation, mesh, solver, boundary-condition and sampling settings for every run.
8. Preserve original CT scans and segmentations; document all derived transformations.
9. Use only data whose access terms permit the intended work.
10. Never commit identifiable patient data, credentials, restricted datasets or inappropriate large generated files to GitHub.
11. Every block needs a reproducible run, software tests and scientific checks.
12. Astra and Sol are assistants; their suggestions must be checked.
13. Do not claim novelty without a literature audit.
14. Do not claim validation without suitable independent evidence.
15. Do not build a large frontend before the scientific workflow is dependable.
16. Never present an unvalidated simulation as a diagnosis or treatment recommendation.

## Immediate next action

Start with **Phase 0 only**: verify the development environment, record versions and write the straight-pipe benchmark protocol. Then move to Phase 1 and complete one simple straight-pipe simulation from geometry through mesh, solver, analysis and report.

**Our rule: one complete block, accepted and documented, then the next block.**
