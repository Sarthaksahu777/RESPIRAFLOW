# RespiraFlow --- Sequential Phase Plan

**Working method:** Build one complete block at a time, end to end. Do
not build all geometry first, then all CFD, then all analysis, then the
interface. Each block must work, be tested, documented and accepted
before the next block begins.

**Project mission:** Investigate how tracheal narrowing geometry affects
airflow, pressure loss and flow resistance, then progressively turn a
verified computational workflow into a clinician-evaluable research
prototype.

**Clinical boundary:** RespiraFlow is a research prototype, not a
diagnostic or treatment device. It must not recommend surgery, diagnose
patients or claim clinical predictive accuracy. Patient data requires
authorised access, appropriate privacy safeguards and institutional
oversight.

------------------------------------------------------------------------

## How we will work

Every phase follows the same cycle:

1.  **Define:** Write the exact question, inputs, outputs and
    assumptions.
2.  **Build:** Implement only what is needed for this block.
3.  **Run:** Execute a complete end-to-end example.
4.  **Check:** Test software behaviour and scientific correctness.
5.  **Record:** Save configuration, versions, outputs, limitations and
    decisions.
6.  **Accept or fix:** Move forward only when the exit criteria are met.

Do not start the next phase just because the code runs. It must produce
interpretable results and pass its acceptance checks.

## Phase 0 --- Project setup

**Goal:** Establish a reproducible development environment.

Tasks: - Create the Git repository. - Add project instructions and a
concise README. - Install and verify Python, Git and the chosen
Windows-compatible CFD workflow. - Record software versions and machine
specifications. - Create a minimal project structure and `.gitignore`. -
Add a small automated test to confirm the Python environment works.

**Deliverable:** A clean repository that runs a simple test.

**Exit criteria:** Git works, Python environment is reproducible,
software versions are recorded, and no large or sensitive data is
committed.

------------------------------------------------------------------------

## Phase 1 --- First complete CFD experiment: simple straight tube

**Goal:** Prove that we can run one complete simulation from geometry to
a quantitative result.

This is a simple engineering test case, not yet a realistic trachea.

Tasks: - Define a simple straight tube with documented dimensions. -
Generate its fluid-domain geometry. - Generate a mesh. - Configure a
justified, simple airflow case. - Run the CFD solver. - Extract flow
rate, pressure at defined sections and velocity. - Calculate pressure
drop using a documented convention. - Create a small result summary and
visualization. - Record solver settings and run instructions.

**Deliverable:** One reproducible straight-tube CFD case with a result
report.

**Exit criteria:** - The case runs reproducibly. - Solver convergence is
assessed. - Mass conservation is checked. - Units and sampling locations
are documented. - Results are physically interpretable and compared with
a suitable simple-flow expectation or benchmark.

Do not move on if this baseline is not understood.

------------------------------------------------------------------------

## Phase 2 --- First airway comparison: normal versus narrowed

**Goal:** Complete the first experiment that directly addresses the
research question.

Tasks: - Create a normal idealised tracheal lumen. - Create one narrowed
version with documented dimensions. - Use comparable modelling
assumptions and boundary conditions. - Mesh and run both cases. -
Extract pressure drop, flow rate, peak velocity and cross-sectional
velocity profiles. - Compare the results in a table and plots. - Explain
what can and cannot be concluded from the simplified model.

**Deliverable:** A reproducible normal-versus-stenosis comparison
report.

**Exit criteria:** - Both cases run successfully. - The comparison uses
consistent definitions and conditions. - Numerical checks are
recorded. - The interpretation does not overstate clinical meaning.

------------------------------------------------------------------------

## Phase 3 --- Controlled geometry experiments

**Goal:** Determine how specific geometric variables affect the
simulated airflow.

Complete one experiment at a time:

### 3A. Area-reduction experiment

Vary narrowing area while holding other geometry parameters fixed.

**Deliverable:** Pressure-drop and velocity results versus area
reduction.

### 3B. Length experiment

Vary the length of the narrowed segment while holding other parameters
fixed.

**Deliverable:** Comparison of pressure loss and downstream flow
features versus narrowing length.

### 3C. Shape experiment

Compare symmetric and eccentric narrowing under matched, clearly defined
conditions.

**Deliverable:** Quantitative and visual comparison of shape effects.

### 3D. Flow-condition experiment

Test a justified range of inlet flow conditions.

**Deliverable:** Results showing how outputs change with the imposed
flow condition.

**Exit criteria for each sub-phase:** The experiment is reproducible,
changes only the intended variable, includes numerical checks, and has a
clear results table and interpretation.

------------------------------------------------------------------------

## Phase 4 --- Numerical reliability and uncertainty

**Goal:** Establish how much confidence can be placed in the
computational outputs.

Tasks: - Select representative cases. - Run coarse, medium and fine
meshes. - Compare primary outputs across mesh resolutions. - Check
solver residuals and mass conservation. - Investigate sensitivity to
relevant boundary-condition assumptions. - Vary selected geometry
dimensions to represent plausible geometry uncertainty. - Record how
uncertainty changes pressure and velocity indicators. - Compare suitable
simple cases with canonical or published benchmarks.

**Deliverable:** Verification, benchmark-comparison and sensitivity
report.

**Exit criteria:** The limits of numerical reliability are documented.
If outputs change substantially with mesh or assumptions, fix the model
or narrow the claims before progressing.

**Important distinction:** Verification checks whether the numerical
problem is solved reliably. Validation checks whether the model
represents reality adequately. A CT scan supplies geometry; it does not
by itself validate airflow predictions.

------------------------------------------------------------------------

## Phase 5 --- CT-to-airway reconstruction proof of concept

**Goal:** Demonstrate that the workflow can use realistic airway
anatomy.

Do this only after the synthetic CFD workflow is reliable.

Tasks: - Review public dataset descriptions, access conditions, licences
and restrictions. - Select a suitable, permitted scan that includes the
required airway anatomy. - Use an appropriate medical-imaging workflow,
such as 3D Slicer, to inspect and segment the airway. - Convert the
segmentation into a 3D airway surface and fluid domain. - Record voxel
spacing, physical scale and segmentation decisions. - Inspect and
document surface quality. - Generate a mesh and run a carefully scoped
simulation. - Preserve the original segmentation and document every
modification.

Potential anatomy resources identified in the initial blueprint include
ATM'22, AeroPath and EXACT'09. Verify current access rules and case
contents. Do not assume these are confirmed tracheal-stenosis cohorts.

**Deliverable:** One permitted CT-derived airway geometry processed
through the pipeline, with provenance and limitations documented.

**Exit criteria:** Data-use terms are followed, geometry is physically
scaled and reviewed, and the case can be processed reproducibly. Do not
make disease-specific claims unless the dataset supports them.

------------------------------------------------------------------------

## Phase 6 --- Patient-specific computational assessment research

**Goal:** Evaluate whether the workflow can produce useful,
interpretable patient-specific computational information.

Requires authorised data and appropriate clinical/biomedical
supervision.

Tasks: - Define a focused study protocol and inclusion criteria with
collaborators. - Obtain required permissions and de-identify data
through approved procedures. - Process suitable airway cases. - Quantify
segmentation and geometry uncertainty. - Run the verified CFD
workflow. - Compare outputs with independent flow-related measurements
or suitable benchmarks where available. - Ask qualified clinicians to
review whether reports are interpretable and relevant. - Document
missing measurements, bias, uncertainty and limitations.

**Deliverable:** A supervised patient-specific research evaluation.

**Exit criteria:** The study has appropriate oversight, reproducible
methods and evidence proportionate to the claims. If independent
validation data are unavailable, describe the work as exploratory
computational analysis, not clinically validated prediction.

------------------------------------------------------------------------

## Phase 7 --- Clinician-evaluable application block

**Goal:** Package the proven workflow into a usable research
application.

Build the smallest useful interface around capabilities that already
work.

Tasks: - Import an approved airway geometry or case. - Display the 3D
airway and its measured geometry. - Run or load a documented CFD case. -
Display pressure and velocity results with units and legends. - Compare
explicitly defined computational scenarios. - Generate a report
containing inputs, solver settings, assumptions, outputs and uncertainty
warnings. - Test the workflow with intended research/clinical users
under supervision.

**Deliverable:** A clinician-evaluable research prototype.

**Exit criteria:** Users can understand what the outputs mean, what
assumptions were used, what the tool cannot conclude, and how the
results were generated.

This is not permission for clinical deployment. Medical-device and
clinical-use requirements must be assessed separately.

------------------------------------------------------------------------

## Phase 8 --- Research communication

**Goal:** Produce a defensible research output.

Tasks: - Complete a literature and novelty audit. - Document the
research question, methods, datasets and permissions. - Report numerical
verification and validation evidence. - Present results with uncertainty
and limitations. - Prepare a paper, poster or technical report. - Make
code and non-restricted data available where licences permit.

**Deliverable:** A research manuscript or technical report with
reproducible supporting materials.

------------------------------------------------------------------------

## Project-wide rules

1.  Scientific correctness comes before features and visual polish.
2.  Never invent physiological values, boundary conditions, benchmark
    results or citations.
3.  Every physical quantity must have explicit units.
4.  State and justify model assumptions.
5.  Assess the flow regime rather than assuming it.
6.  Keep raw inputs, generated geometry, solver settings and results
    traceable.
7.  Do not overwrite original scans or segmentations.
8.  Do not commit identifiable medical data, credentials or large raw
    datasets to Git.
9.  Use only data whose access terms permit the intended work.
10. Every block needs tests, a reproducible run and a written result.
11. Astra and Sol are assistants; their output must be reviewed and
    tested.
12. Do not claim novelty or clinical usefulness without evidence.
13. Do not build a large frontend before the underlying scientific
    workflow is dependable.
14. Never present an unvalidated simulation as a diagnosis or treatment
    recommendation.

## Immediate next action

Start with **Phase 0 only**. Once the environment and repository are
verified, begin Phase 1: one simple straight-tube simulation from
geometry through mesh, solver, analysis and report.

**Our rule: one complete block, accepted and documented, then the next
block.**
