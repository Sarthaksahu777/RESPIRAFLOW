# RespiraFlow — Project Overview

**A computational research platform for understanding airflow through narrowed airways.**  
**Version:** 1.0  
**Date:** 2 December 2026

---

## 1. The idea in one minute

Imagine a pipe carrying air. If part of the pipe becomes narrower, air has to pass through a smaller space. Its speed and pressure distribution can change, and complex flow patterns may form downstream.

The trachea is the main airway carrying air towards the lungs. An abnormal narrowing of the trachea is called **tracheal stenosis**.

A CT scan can show us the shape of the airway. But anatomy alone does not tell us exactly how air moves through it.

**RespiraFlow aims to bridge that gap.** It reconstructs the airway as a three-dimensional computational geometry, simulates airflow through that geometry, calculates aerodynamic measurements and communicates how sensitive those measurements are to modelling assumptions.

Think of it as a virtual flow laboratory for the airway. We can test carefully defined digital geometries and compare the predicted airflow without physically altering an airway.

## 2. Why it matters

A narrowing may affect:

- How quickly air moves through the narrowed region.
- How much pressure is lost across the region.
- The relationship between pressure difference and airflow rate.
- How the airflow is distributed downstream.
- Whether local flow separation or recirculation develops.

Two airways can have similar minimum cross-sectional areas but different lengths, shapes or transitions. Those differences may affect their airflow behaviour.

A CFD model lets us investigate these effects under specified conditions. It does not automatically tell us whether a person needs treatment or how severe their disease is clinically.

## 3. What exactly are we building?

RespiraFlow has two connected parts.

### Part A — The scientific engine

This is the core of the project and the most important part to get right.

It will:

1. Accept or generate a three-dimensional airway lumen geometry.
2. Prepare the geometry and computational mesh.
3. Define air properties, wall assumptions and inlet/outlet conditions.
4. Solve the governing fluid-flow equations using a CFD solver.
5. Extract pressure, velocity and other selected measurements.
6. Check conservation, convergence and mesh sensitivity.
7. Repeat simulations with controlled changes in geometry or assumptions.
8. Record the exact settings that produced each result.

The scientific engine must be reproducible. A result should be traceable to the geometry, mesh, boundary conditions, solver settings and analysis procedure that produced it.

### Part B — The application

The eventual application will make the verified scientific engine usable and interpretable.

It may include:

- A 3D airway viewer.
- Anatomical measurements such as minimum cross-sectional area and stenosis length.
- Pressure and velocity visualisations.
- Comparisons between explicitly defined geometry scenarios.
- Mesh and sensitivity information.
- A report containing results, units, assumptions and limitations.

The application comes after the engine. A polished dashboard cannot compensate for unreliable physics.

## 4. The central research question

**How do tracheal stenosis geometry and uncertainty in airway reconstruction and computational modelling influence predicted airflow characteristics, particularly pressure drop, estimated flow resistance and velocity distribution?**

This is deliberately more focused than simply asking whether CFD can simulate stenosis. That broad capability has already been demonstrated in published research.

The proposed research contribution is to understand how reliable the predicted measurements are when the geometry and modelling assumptions are varied within plausible ranges. A formal literature audit is still needed before claiming that this exact research question is novel.

## 5. How the system works

<pre>
CT scan or synthetic geometry
          |
          v
3D airway lumen reconstruction
          |
          v
Geometry checks and measurement
          |
          v
Computational mesh generation
          |
          v
Fluid properties and boundary conditions
          |
          v
CFD solver
          |
          v
Pressure and velocity fields
          |
          v
Quantitative analysis
          |
          v
Verification and sensitivity analysis
          |
          v
Visualisation and research report
</pre>

Each stage has to be checked. Errors in geometry or boundary conditions can propagate into the final results.

## 6. What physics are we modelling?

The initial model will use the incompressible Newtonian form of the Navier–Stokes equations where the assumptions are appropriate.

Continuity:

\[
\nabla \cdot \mathbf{u} = 0
\]

Momentum:

\[
\rho\left(\frac{\partial\mathbf{u}}{\partial t} + \mathbf{u}\cdot\nabla\mathbf{u}\right)
= -\nabla p + \mu\nabla^2\mathbf{u} + \mathbf{f}
\]

The model uses these equations to calculate how pressure and velocity vary through the airway geometry.

The first simulations will use simplified conditions, such as rigid walls and steady flow, where justified. Later models may consider time-varying inspiration and more complex flow regimes. Reynolds number and other relevant checks will guide the choice of flow model; we will not assume that every airway case is laminar.

## 7. What will RespiraFlow measure?

| Output | Meaning | Why it matters |
|---|---|---|
| Pressure drop | Pressure difference across a defined region | Shows simulated pressure loss |
| Flow rate | Volume of air passing per unit time | Defines the operating condition |
| Estimated flow resistance | Pressure drop divided by flow rate | Compares pressure loss relative to airflow under stated conditions |
| Peak velocity | Maximum local airflow speed | Shows local acceleration |
| Velocity profile | Distribution of airflow speed across a section | Shows how flow is distributed |
| Recirculation | Local reverse or returning flow | Helps inspect downstream flow structures |
| Wall shear stress | Tangential fluid stress at the wall | A possible secondary research measurement |

The location, calculation method and units for each measurement must be specified. More output metrics do not automatically mean better science.

## 8. Why uncertainty is central

A CT scan is not a perfect 3D airway model. The airway surface must be segmented and reconstructed. Different segmentation thresholds, image resolution, smoothing and manual corrections can produce different geometries.

The CFD result can also change with:

- Mesh resolution.
- Inlet flow rate and velocity profile.
- Outlet boundary condition.
- Air-property assumptions.
- Wall assumptions.
- Numerical settings.

RespiraFlow will investigate how these changes affect the outputs. Instead of showing only one apparently exact number, the eventual application should communicate sensitivity and limitations alongside the calculated value.

For example, it may report that a predicted pressure drop changes by a certain amount across tested plausible geometry variants. The method used to construct those variants and calculate that range must be documented.

## 9. The development sequence

We will build vertically, one complete experiment at a time. Each stage follows:

**Define → Build → Run → Check → Record → Accept or fix.**

| Stage | What we build | What it proves |
|---|---|---|
| 0. Setup | Repository, environment, documentation and reproducible project structure | The project is organised and repeatable |
| 1. Straight pipe | Geometry, mesh, solver, analysis and benchmark | The CFD workflow can reproduce a known case |
| 2. First stenosis | Normal and one narrowed idealised airway | The workflow handles the first airway comparison |
| 3. Geometry experiments | Area, length and shape variations | The effect of controlled geometry changes can be examined |
| 4. Reliability | Mesh, conservation, boundary-condition and geometry sensitivity | The stability and limits of predictions are understood |
| 5. CT reconstruction | One realistic, permitted airway anatomy | The workflow can process realistic geometry |
| 6. Patient-specific research | Authorised cases and independent validation | The methods can be evaluated on suitable real-world data |
| 7. Application | Viewer, measurements, simulation results and uncertainty reporting | Verified capabilities can be presented to users |
| 8. Research communication | Literature audit, report and manuscript/poster | Claims are supported and limitations are explicit |

Do not start patient-specific modelling or dashboard development before the simpler scientific stages pass their exit criteria.

## 10. Potential applications

### Near-term: computational research

- Compare idealised stenosis geometries under controlled flow conditions.
- Study how narrowing changes pressure drop and velocity distribution.
- Investigate the influence of stenosis length and shape.
- Examine sensitivity to segmentation and modelling choices.
- Create reproducible simulation datasets for scientific analysis.

### Longer-term: patient-specific airway research

- Reconstruct airway anatomy from appropriately authorised CT scans.
- Quantify airway dimensions and narrowing geometry.
- Simulate airflow through an individual reconstructed geometry.
- Compare explicitly defined hypothetical geometries.
- Communicate assumptions, sensitivity and uncertainty in a report.

### Potential clinical relevance

If the framework is independently validated and evaluated with qualified specialists, it may help clinicians and researchers investigate the functional consequences of airway geometry. This is a future possibility, not a proven clinical capability of the current project.

## 11. What RespiraFlow will not claim

The project will not claim to:

- Diagnose tracheal stenosis autonomously.
- Determine an individual's clinical severity from CFD alone.
- Recommend surgery or select a treatment.
- Predict individual clinical outcomes.
- Replace CT interpretation, pulmonary function testing or specialist judgement.
- Be clinically validated simply because its solver converges.

Clinical use would require suitable independent validation, specialist oversight, authorised data and applicable regulatory review.

## 12. Why not start with AI?

This is primarily a computational fluid mechanics project, not an AI classification project.

AI may eventually help with segmentation, automation or surrogate modelling. But it cannot repair an incorrect physical model or establish that a CFD result is valid.

The correct order is:

1. Understand the physical problem.
2. Build a deterministic model.
3. Verify the numerical method.
4. Compare against independent evidence where possible.
5. Quantify uncertainty.
6. Consider AI only where it solves a defined problem and can be evaluated appropriately.

## 13. What success looks like

### First milestone

A straight-pipe CFD simulation that:

- Uses documented geometry and physical properties.
- Produces a converged solution.
- Conserves mass within predefined tolerance.
- Shows mesh sensitivity has been assessed.
- Agrees sufficiently with a suitable analytical benchmark.

### First airway milestone

A normal and narrowed idealised tracheal model that:

- Uses the same clearly defined operating conditions.
- Has documented geometry and mesh.
- Produces reproducible pressure and velocity results.
- Passes the chosen numerical checks.

### Research milestone

A controlled study that quantifies how selected geometric and modelling uncertainties affect primary CFD outputs and compares its methods and results with prior literature.

### Long-term application milestone

A research application that makes verified results inspectable, traceable and understandable, while displaying limitations and uncertainty.

## 14. Selected starting literature

These papers provide a starting point for learning and research-gap assessment. The list is not a systematic review.

1. Brouns et al. (2007), *Tracheal stenosis: a flow dynamics study.* https://doi.org/10.1152/japplphysiol.01063.2006
2. Mylavarapu et al. (2009), *Validation of computational fluid dynamics methodology used for human upper airway flow simulations.* https://doi.org/10.1016/j.jbiomech.2009.03.035
3. Cheng et al. (2018), *Investigating the effects of laryngotracheal stenosis on upper airway aerodynamics.* https://doi.org/10.1002/lary.26954
4. Cherobin et al. (2018), *Sensitivity of nasal airflow variables computed via computational fluid dynamics to the computed tomography segmentation threshold.* https://doi.org/10.1371/journal.pone.0207178
5. Faizal et al. (2020), *Computational fluid dynamics modelling of human upper airway: A review.* https://doi.org/10.1016/j.cmpb.2020.105627
6. Ding et al. (2023), *Stenotic geometry effects on airflow dynamics and respiration for central airway obstruction.* https://doi.org/10.1016/j.cmpb.2023.107760
7. Crosby et al. (2023), *Computational fluid dynamics model of laryngotracheal stenosis and correlation to pulmonary function measures.* https://doi.org/10.1016/j.resp.2023.104037
8. Rutter et al. (2026), *Computational fluid dynamics as an objective measure for assessing congenital tracheal stenosis: Proof-of-concept study.* https://doi.org/10.1016/j.xjon.2025.09.027

## 15. One-sentence definition

**RespiraFlow is an uncertainty-aware computational research platform that reconstructs tracheal airway geometry, simulates airflow through it and evaluates how reliable the predicted aerodynamic measurements are.**

---

**Guiding principle:** Research first. Numerical reliability before complexity. Clinical claims only after validation.
