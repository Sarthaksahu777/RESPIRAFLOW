# RespiraFlow
## An Uncertainty-Aware Computational Framework for Patient-Specific Airway Flow Analysis

**Document type:** Research project proposal  
**Project area:** Computational physiology, biomedical engineering and computational fluid dynamics (CFD)  
**Initial disease focus:** Tracheal stenosis  
**Project status:** Research and engineering prototype  
**Version:** 1.0  
**Date:** 2 December 2026

---

## 1. Abstract

Tracheal stenosis is an abnormal narrowing of the trachea that can alter respiratory airflow, increase pressure losses and produce complex flow patterns. Computed tomography (CT) provides anatomical information about the airway, but anatomical measurements alone do not fully describe the aerodynamic consequences of an obstruction.

RespiraFlow proposes the development of a reproducible computational framework for analysing airflow through normal and stenotic tracheal geometries using computational fluid dynamics (CFD). The project will begin with idealised three-dimensional airway geometries and controlled simulations. Experiments will investigate how stenosis cross-sectional area, length and shape influence pressure drop, estimated flow resistance, peak velocity and downstream flow features under defined inspiratory conditions.

The central proposed research direction is to investigate how uncertainty in airway geometry reconstruction and computational modelling assumptions affects predicted aerodynamic results. The project will examine sensitivity to geometric perturbations, segmentation choices, mesh resolution and boundary conditions. It will distinguish numerical verification from physical validation and will compare simulations against analytical solutions or suitable published benchmarks wherever possible.

After the synthetic workflow is established and verified, it will be extended to realistic airway geometries reconstructed from appropriately licensed CT datasets. The longer-term engineering objective is a research platform that presents airway anatomy, simulation outputs, quantitative measurements and uncertainty information in an interpretable way.

RespiraFlow is not proposed as an autonomous diagnostic or treatment-planning system. Any future clinical use would require independent validation, qualified clinical collaboration, appropriate permissions and applicable regulatory review.

## 2. Background and motivation

The trachea is the main airway connecting the upper respiratory tract to the bronchi. Its internal passage is the airway lumen. In tracheal stenosis, the lumen becomes narrowed. This changes the conditions under which air moves through the airway and can produce local acceleration, pressure loss and altered downstream flow patterns.

A CT scan can show airway anatomy and help locate a narrowed region. However, a static anatomical image does not directly provide a complete description of airflow through that geometry. CFD offers a way to investigate fluid motion by numerically solving equations that describe the conservation of mass and momentum.

Previous research has applied CFD to idealised stenoses, CT-derived upper-airway geometries and patient-specific laryngotracheal or congenital tracheal stenosis. Therefore, the broad idea of simulating airflow through a narrowed trachea is already established. A project that only creates a digital trachea, runs a solver and displays velocity contours would be a useful learning exercise, but would not by itself establish a research contribution.

A more defensible direction is to study the reliability of the predictions. Airway geometry is reconstructed from medical images, and reconstruction involves decisions such as segmentation thresholding, surface smoothing and artefact handling. Numerical results also depend on mesh resolution, boundary conditions, flow assumptions and solver settings. These choices may affect predicted pressure drop, velocity and resistance.

RespiraFlow will therefore treat reliability, reproducibility and uncertainty as central engineering concerns rather than optional additions.

## 3. Research problem

The research problem is that CFD-derived airway measurements may depend materially on uncertainty in the reconstructed airway geometry and on the assumptions used in the simulation.

Potential sources of uncertainty include:

- CT image resolution, voxel spacing and partial-volume effects.
- Segmentation thresholds and manual segmentation decisions.
- Surface smoothing, reconstruction and geometric repair.
- Mesh density and mesh quality.
- Inlet flow rate or velocity profile.
- Outlet boundary condition and domain length.
- Assumptions about air properties, flow regime and wall behaviour.

If these inputs are uncertain, reporting a single predicted pressure drop or peak velocity without documenting sensitivity may create a misleading impression of precision.

The project will investigate both the aerodynamic effects of stenosis geometry and the robustness of the computed outputs under plausible variations in the inputs and modelling choices.

## 4. Aim

To develop and verify a reproducible computational framework for analysing airflow through normal and stenotic tracheal geometries, and to investigate how geometric and modelling uncertainty influences the reliability of predicted aerodynamic measurements.

## 5. Research questions

### Primary research question

How do tracheal stenosis geometry and uncertainty in airway reconstruction and computational modelling influence predicted airflow characteristics, particularly pressure drop, estimated flow resistance and velocity distribution?

### Supporting questions

1. How does narrowing of the tracheal cross-sectional area influence pressure drop and peak airflow velocity under defined flow conditions?
2. How do stenosis length and shape affect airflow behaviour when other experimental conditions are controlled?
3. How sensitive are CFD outputs to changes in reconstructed airway geometry?
4. How does mesh resolution influence the stability of calculated aerodynamic indicators?
5. How sensitive are the outputs to plausible changes in inlet and outlet conditions?
6. Which outputs remain comparatively stable, and which are highly sensitive to geometric or modelling choices?
7. To what extent do results from idealised models carry over to realistic CT-derived airway geometries?

## 6. Objectives

1. **Establish the computational foundation.** Develop a working workflow for geometry creation, mesh generation, CFD simulation, analysis and reporting.
2. **Verify the numerical setup.** Establish a straight-pipe benchmark and assess solver convergence, mass conservation and mesh sensitivity.
3. **Develop idealised stenosis geometries.** Create reference and narrowed airway models with controlled variations in cross-sectional area, length and shape.
4. **Quantify aerodynamic effects.** Calculate pressure drop, estimated flow resistance, peak velocity and velocity profiles under clearly defined conditions.
5. **Investigate uncertainty.** Examine sensitivity to mesh resolution, geometric perturbations, segmentation choices and boundary conditions.
6. **Extend to realistic anatomy.** Develop a CT-to-airway reconstruction workflow using appropriately licensed anatomical data.
7. **Build a research application.** Present geometry, simulation results, measurements, assumptions and uncertainty in an interpretable interface.

## 7. Scope and boundaries

### Included in the initial scope

- Idealised tracheal lumen geometries.
- Normal reference and stenotic configurations.
- Rigid-wall simulations as an initial simplification.
- Steady flow initially, with transient breathing conditions considered later.
- Controlled area, length and shape experiments.
- Numerical verification and sensitivity analysis.
- CT-derived anatomy only after the synthetic workflow is reliable.

### Outside the initial scope

- Autonomous diagnosis of tracheal stenosis.
- Individual clinical severity classification.
- Surgical or treatment recommendations.
- Medication recommendations or clinical risk scores.
- Claims of improved patient outcomes.
- A complete model of the lungs, small airways or all respiratory diseases.
- Fluid–structure interaction or dynamic airway collapse in the first prototype.

These exclusions can be reconsidered only as separate research questions with appropriate expertise, data and validation.

## 8. Methodology

The project will follow a sequential build-and-verify process. Each stage must produce a reproducible result and meet its exit criteria before the next stage begins.

### Stage 1 — Literature review and research specification

Review research on tracheal stenosis, upper-airway CFD, patient-specific airway reconstruction, numerical verification, experimental validation and CT segmentation uncertainty.

For each relevant study, record:

- Geometry source and anatomical coverage.
- Synthetic or patient-specific model type.
- Solver and flow formulation.
- Inlet and outlet boundary conditions.
- Wall assumptions.
- Primary and secondary outputs.
- Numerical verification methods.
- Physical validation methods and data sources.
- Sample size and study limitations.

The proposed novelty must be checked against this matrix and refined with scientific or biomedical engineering supervision. The project will not claim that patient-specific airway CFD or stenosis parameter sweeps are new.

### Stage 2 — Straight-pipe CFD benchmark

Create a simple cylindrical pipe with a known diameter and length. Specify fluid properties, inlet and outlet conditions, and wall behaviour. Generate an initial mesh and solve a controlled flow case.

For a fully developed laminar pipe-flow case, compare the simulated pressure drop and velocity profile with the Hagen–Poiseuille analytical solution. The selected conditions must be checked to ensure that the analytical assumptions apply.

Assess:

- Inlet and outlet flow-rate balance.
- Solver convergence.
- Pressure drop.
- Velocity profile.
- Mesh sensitivity.
- Units and dimensional consistency.

This stage demonstrates that the computational pipeline can reproduce a known reference problem before more complex airway geometries are introduced.

### Stage 3 — Idealised airway geometry

Create a normal reference airway and controlled stenotic variants. Geometric variables may include:

- Cross-sectional area reduction.
- Stenosis length.
- Symmetric versus eccentric shape.
- Smooth versus abrupt transitions, where geometrically justified.

Initially vary one parameter at a time. Parameter ranges must be justified from literature or supervisor guidance and described as idealised test cases, not as universal clinical severity categories.

### Stage 4 — Physical model and CFD simulation

The initial model may use the incompressible Newtonian Navier–Stokes equations where the assumptions are appropriate:

**Continuity**

\[
\nabla \cdot \mathbf{u} = 0
\]

**Momentum**

\[
\rho\left(\frac{\partial\mathbf{u}}{\partial t} + \mathbf{u}\cdot\nabla\mathbf{u}\right)
= -\nabla p + \mu\nabla^2\mathbf{u} + \mathbf{f}
\]

where \(\mathbf{u}\) is velocity, \(\rho\) is density, \(p\) is pressure, \(\mu\) is dynamic viscosity and \(\mathbf{f}\) represents body forces.

Initial assumptions may include:

- Rigid airway walls with a no-slip wall condition.
- Simplified steady inspiratory flow.
- Defined air density, viscosity and temperature assumptions.
- Explicitly defined inlet and outlet conditions.

The Reynolds number must be calculated for the selected flow conditions. Laminar, transitional or turbulent treatment must be justified rather than assumed. A transient inspiratory waveform, more complex flow models and fluid–structure interaction are later extensions only when supported by the research question and available evidence.

### Stage 5 — Quantitative airflow analysis

Primary outputs:

**Pressure drop**

\[
\Delta P = P_{\mathrm{upstream}} - P_{\mathrm{downstream}}
\]

Pressure locations or cross-sectional sampling planes must be defined consistently.

**Estimated flow resistance**

\[
R = \frac{\Delta P}{Q}
\]

where \(Q\) is volumetric flow rate. The units and flow conditions must be stated. In nonlinear flow regimes, this ratio is an operating-point measure, not necessarily a constant material-like property.

**Peak velocity**

Maximum calculated velocity in a specified region. This metric can be sensitive to geometry and mesh resolution.

**Velocity distribution**

Velocity profiles and cross-sectional maps at predefined locations.

**Flow separation and recirculation**

Regions where flow departs from the main downstream direction or develops local reverse-flow patterns. The method used to identify these regions must be defined.

Wall shear stress, pressure recovery and flow uniformity may be secondary outputs if they are computed reliably and answer a defined question.

### Stage 6 — Numerical verification

Verification will include:

- At least three mesh resolutions for representative cases.
- Mesh-sensitivity assessment of the primary outputs.
- Residual and convergence monitoring.
- Mass conservation checks.
- Inlet/outlet flow-rate consistency.
- Comparison with analytical solutions or suitable published benchmarks.
- Recording solver settings, mesh quality and numerical schemes.

A solver completing without an error is not sufficient evidence of verification. Quantitative acceptance criteria will be specified before final parameter experiments.

### Stage 7 — Geometry and modelling uncertainty

Investigate how plausible variations in uncertain inputs influence predicted outputs. Potential variables include:

- Segmentation threshold or segmentation boundary.
- Small changes to lumen dimensions.
- Surface smoothing and geometric repair.
- Mesh density and mesh-generation settings.
- Inlet flow rate and velocity profile.
- Outlet assumptions and domain length.

For CT-derived geometry, retain the original segmentation and document all transformations. Where feasible, construct multiple plausible variants of the same anatomy and run comparable simulations.

Report output ranges, sensitivity measures or other suitable uncertainty summaries rather than presenting every result as an exact value. The uncertainty method must match the number and type of tested variations; do not imply a statistical confidence interval unless a defensible statistical model supports it.

### Stage 8 — CT-based airway reconstruction

Only after the synthetic CFD workflow is reliable:

1. Confirm dataset licence, access conditions and permitted uses.
2. Load an authorised CT volume in an appropriate medical imaging tool.
3. Identify and segment the tracheal lumen.
4. Review the segmentation for artefacts and anatomical plausibility.
5. Generate a three-dimensional surface.
6. Preserve the original mask and document smoothing or repair.
7. Record voxel spacing, image limitations and segmentation decisions.
8. Prepare the geometry for meshing and CFD.
9. Compare realistic geometry results with selected idealised cases.

Potential resources include ATM’22, AeroPath and EXACT’09. These resources must be assessed individually. Public airway datasets are not automatically stenosis cohorts and may not contain pressure, flow or pulmonary-function measurements needed for validation.

### Stage 9 — Validation and interpretation

Verification and validation are separate activities.

- **Verification:** Does the numerical implementation solve the chosen mathematical model consistently and accurately?
- **Validation:** Does the mathematical model reproduce relevant behaviour observed in an independent physical system?

Initial comparisons may use analytical solutions and published benchmarks. Later work may use physical flow-phantom measurements, independent experimental airflow data or appropriately authorised clinical measurements.

CT anatomy alone is not validation of airflow predictions. Clinical interpretation requires qualified collaborators and independent evidence.

## 9. Experimental design

Experiments should vary one factor at a time initially, followed by selected combined-factor tests if justified.

| Experiment | Independent variable | Primary outputs |
|---|---|---|
| Baseline | Reference geometry | Pressure and velocity profiles; flow balance |
| Area sweep | Cross-sectional area reduction | Pressure drop; peak velocity; estimated resistance |
| Length sweep | Stenosis length | Pressure drop; downstream flow features |
| Shape sweep | Symmetric versus eccentric geometry | Velocity distribution; pressure loss; recirculation |
| Flow-condition sweep | Inlet flow condition | Changes in pressure drop and velocity |
| Mesh study | Mesh resolution | Sensitivity of primary outputs |
| Geometry sensitivity | Plausible geometric variants | Robustness of predicted outputs |
| Boundary-condition sensitivity | Inlet/outlet assumptions | Robustness of predicted outputs |

The final parameter ranges and number of cases will be chosen after the baseline pipeline is working and computational cost has been measured.

## 10. Primary measurements

| Measurement | Meaning | Purpose |
|---|---|---|
| Cross-sectional area | Area of airway lumen at a defined plane | Describe anatomy and narrowing |
| Stenosis length | Longitudinal extent of narrowing | Describe obstruction geometry |
| Pressure drop | Pressure difference between defined locations | Quantify simulated pressure loss |
| Estimated flow resistance | Pressure drop divided by volumetric flow rate | Compare operating points under stated conditions |
| Peak velocity | Maximum local velocity in a defined region | Identify local acceleration |
| Velocity profile | Velocity distribution across selected sections | Examine flow redistribution |
| Recirculation | Defined region of local reverse or returning flow | Examine downstream flow structure |
| Mesh sensitivity | Output change across mesh resolutions | Assess numerical robustness |
| Geometry sensitivity | Output change across plausible geometries | Assess reconstruction sensitivity |

Pressure drop and velocity indicators will be prioritised. More metrics are not automatically better; every reported measurement must have a defined location, calculation method, unit and scientific purpose.

## 11. Software and technical stack

| Tool | Proposed role |
|---|---|
| Python | Parameter generation, automation, analysis, plots and reporting |
| Gmsh | Geometry preparation and computational mesh generation |
| OpenFOAM or a compatible CFD environment | Numerical solution of airflow equations |
| ParaView | Scientific visualisation and inspection of results |
| 3D Slicer | CT visualisation and airway segmentation |
| Git and GitHub | Version control, collaboration and reproducibility |

The precise solver and Windows-compatible workflow must be tested before the project commits to a full simulation pipeline. Record software versions and solver settings. No GPU purchase is assumed for the initial small-scale CFD work.

## 12. Expected deliverables

### Research deliverables

1. Literature review and research-gap assessment.
2. One-page experimental protocol with assumptions and acceptance criteria.
3. Straight-pipe CFD benchmark and comparison with an analytical solution.
4. Idealised normal and stenotic airway geometries.
5. Reproducible simulation cases and analysis scripts.
6. Mesh-convergence, mass-conservation and solver-convergence reports.
7. Controlled stenosis parameter-study results.
8. Geometry and boundary-condition sensitivity analysis.
9. CT-derived airway reconstruction demonstration, subject to data permissions.
10. Technical report, scientific plots and a research presentation or manuscript draft.

### Software deliverable

A research prototype that organises airway geometries, simulation configurations, computed measurements, visualisations and sensitivity results. Each result should be traceable to the geometry, mesh, boundary conditions, solver settings and analysis method that produced it.

## 13. Long-term application and potential clinical relevance

The longer-term vision is a patient-specific airway analysis platform for research and potential evaluation by qualified clinicians.

Possible capabilities include:

**A. Three-dimensional airway reconstruction**  
Load appropriately authorised CT data and create a reviewable 3D airway representation.

**B. Anatomical quantification**  
Display minimum cross-sectional area, narrowing location, stenosis length and geometric asymmetry, with measurement definitions and limitations.

**C. Computational airflow analysis**  
Visualise predicted pressure distribution, velocity fields and downstream flow patterns.

**D. Controlled scenario comparison**  
Compare explicitly defined hypothetical geometries or boundary conditions. Such comparisons are computational experiments, not automatic surgical recommendations.

**E. Uncertainty-aware reporting**  
Show assumptions, mesh sensitivity, geometric uncertainty and limitations alongside predicted values.

**F. Reproducible research reporting**  
Generate consistent reports containing anatomy, computational settings, results and uncertainty information.

The potential clinical value is to help specialists investigate the functional consequences of airway geometry. This value has not yet been established by the RespiraFlow project. Diagnosis, treatment recommendations, individual risk assessment or clinical deployment require independent validation, clinical oversight and applicable regulatory review.

## 14. Proposed timeline

The following 10–12-week schedule is a target for a first verified prototype, not a promise of a complete patient-specific clinical platform.

| Period | Activities | Expected output |
|---|---|---|
| Weeks 1–2 | Literature review, fluid mechanics fundamentals, software setup | Research protocol and working environment |
| Weeks 3–4 | Straight-pipe geometry, meshing and benchmark setup | Documented geometry and mesh |
| Weeks 5–6 | Baseline CFD and debugging | Converged benchmark with conservation checks |
| Weeks 7–8 | Idealised stenosis experiments | Initial parameter-study results |
| Weeks 9–10 | Mesh and modelling sensitivity | Numerical reliability report |
| Weeks 11–12 | Benchmark comparison and interpretation | First verified research prototype |

CT-based anatomy, disease-specific datasets, independent physical validation and clinical evaluation are later extensions. Their timelines depend on data access, supervision, computational capacity and validation resources.

## 15. Risks and limitations

| Risk or limitation | Response |
|---|---|
| Simplified rigid-wall or steady-flow assumptions | State them clearly; assess more realistic models only when justified |
| CT segmentation uncertainty | Preserve masks, document decisions and test plausible variants |
| Numerical sensitivity | Perform mesh, convergence and conservation checks |
| Uncertain boundary conditions | Define the physical question and perform sensitivity tests |
| Dataset not containing stenosis cases | Verify cohort contents and labels before making disease-specific claims |
| Dataset licence or privacy restrictions | Review data-use terms; do not redistribute or upload restricted data |
| Excessive computational cost | Begin with small geometries and benchmark resource use |
| Unsupported clinical interpretation | Keep outputs research-oriented and involve qualified specialists for clinical evaluation |

## 16. Proposed research contribution

The initial contribution will be a documented and reproducible CFD workflow for investigating airflow through idealised tracheal stenosis, including verification against known references and controlled geometry experiments.

The proposed extension is a systematic investigation of how geometric reconstruction and modelling uncertainty affect the robustness of key aerodynamic outputs. The final contribution must be narrowed after a literature audit establishes what has and has not already been studied.

The project will not claim novelty merely from applying CFD to tracheal stenosis, creating a patient-specific model or displaying pressure and velocity contours.

## 17. Conclusion

RespiraFlow connects medical-image-derived airway geometry, computational fluid mechanics and scientific software engineering in a single research framework. It will investigate how airway narrowing influences airflow while treating numerical reliability and uncertainty as essential parts of the analysis.

The immediate goal is a small, reproducible and verified computational experiment. The longer-term goal is a patient-specific airway research platform that can communicate anatomical measurements, simulated airflow behaviour and uncertainty in a transparent way.

**Research first. Numerical reliability before complexity. Clinical claims only after validation.**

## 18. Selected references

The following papers form a starting bibliography. Bibliographic details and access should be checked against the publisher or indexing record before formal submission. This list is not a systematic review.

1. Brouns, M. et al. (2007). *Tracheal stenosis: a flow dynamics study.* Journal of Applied Physiology. https://doi.org/10.1152/japplphysiol.01063.2006
2. Mylavarapu, G. et al. (2009). *Validation of computational fluid dynamics methodology used for human upper airway flow simulations.* Journal of Biomechanics. https://doi.org/10.1016/j.jbiomech.2009.03.035
3. Cheng, T. et al. (2018). *Investigating the effects of laryngotracheal stenosis on upper airway aerodynamics.* The Laryngoscope. https://doi.org/10.1002/lary.26954
4. Cherobin, G. B. et al. (2018). *Sensitivity of nasal airflow variables computed via computational fluid dynamics to the computed tomography segmentation threshold.* PLOS ONE. https://doi.org/10.1371/journal.pone.0207178
5. Xu, et al. (2020). *Investigation of inhalation and exhalation flow pattern in a realistic human upper airway model by PIV experiments and CFD simulations.* PubMed record: https://pubmed.ncbi.nlm.nih.gov/32026145/ (Verify complete author and journal details before formal citation.)
6. Faizal, W. M. et al. (2020). *Computational fluid dynamics modelling of human upper airway: A review.* Computer Methods and Programs in Biomedicine. https://doi.org/10.1016/j.cmpb.2020.105627
7. Monjezi, M. et al. (2023). *Evaluation of the Tracheal Stenosis Effects on Airway Resistance and Work of Breathing Using Computational Fluid Dynamics.* Tanaffos. https://pmc.ncbi.nlm.nih.gov/articles/PMC11016927/
8. Ding, M. et al. (2023). *Stenotic geometry effects on airflow dynamics and respiration for central airway obstruction.* Computer Methods and Programs in Biomedicine. https://doi.org/10.1016/j.cmpb.2023.107760
9. Crosby, T. et al. (2023). *Computational fluid dynamics model of laryngotracheal stenosis and correlation to pulmonary function measures.* Respiratory Physiology & Neurobiology. https://doi.org/10.1016/j.resp.2023.104037
10. Kirby, M. and Smith, B. (2023). *Quantitative CT Scan Imaging of the Airways for Diagnosis and Management of Lung Disease.* CHEST. https://doi.org/10.1016/j.chest.2023.02.044
11. Akor, et al. (2024). *Forward Computational Modeling of Respiratory Airflow.* Applied Sciences. https://doi.org/10.3390/app142411591 (Verify complete author details before formal citation.)
12. Rutter, C. et al. (2026). *Computational fluid dynamics as an objective measure for assessing congenital tracheal stenosis: Proof-of-concept study.* JTCVS Open. https://doi.org/10.1016/j.xjon.2025.09.027

---

**Document note:** This proposal is a research plan, not evidence that the proposed software or clinical capability has already been built or validated. Scope, numerical assumptions, datasets, software versions and acceptance criteria should be reviewed with an appropriate CFD or biomedical engineering supervisor before execution.
