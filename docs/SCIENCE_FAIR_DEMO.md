# RespiraFlow science-fair demonstration

**Tagline:** Beyond airway anatomy. Into airflow.

## 3–5 minute walkthrough

1. **Start on the landing page (20 seconds).** Say: “CT shows airway anatomy. RespiraFlow explores how airway geometry influences airflow.” Introduce the question: *How does CT-derived airway geometry influence simulated airflow distribution and pressure losses?* Explain that this is an engineering research prototype, not a diagnostic tool.
2. **Follow CT to reconstruction (40 seconds).** Show the CT-derived airway and 3D model. CT provides image intensities; segmentation marks a lumen; surface reconstruction turns that label into a computational boundary. Segmentation is an interpretation of image data, not a direct measurement of flow.
3. **Open the baseline CFD view (45 seconds).** Select Case 03 at 6 L/min. Explain that the colours show computed speed in m/s (or static gauge pressure in Pa). The model solves steady incompressible flow in a rigid reconstructed domain under prescribed engineering boundary conditions. Particle paths trace that steady field; they are not a breathing cycle.
4. **Demonstrate controlled narrowing first (60 seconds).** Compare baseline with the 25%, 50% and 65% area-reduction geometries at the same 6 L/min. Static pressure drop rises from 0.24384 Pa (baseline) to 0.30879, 0.71283 and 1.55728 Pa. Explain that these are controlled computational modifications of one geometry, not observed disease.
5. **Show shape at matched throat area (45 seconds).** Compare 50% concentric and eccentric cases. Their sampled minimum areas are 107.019 and 107.037 mm². At 6 L/min, static drops are 0.712827 and 0.916079 Pa; right outlet shares are 46.6049% and 65.4123%. Shape/location changes the simulated flow pattern even at similar sampled area. Discretization and mesh differences remain possible contributors.
6. **Show two reconstructed cases and evidence (45 seconds).** Case 02 and Case 03 are a two-case comparison only; they differ in segmentation and domain cuts. Finish with the analytical pipe benchmark and three-mesh sensitivity table. Static pressure drop changes by +7.80% coarse-to-fine and +1.75% fine-to-refined; total-pressure loss is non-monotonic (0.120206, 0.126556, 0.125312 Pa). Mesh independence is unresolved.
7. **Close with scope (20 seconds).** CFD adds model-based functional quantities to geometry, under specified assumptions. It does not establish patient physiology, diagnosis, clinical accuracy, or outcomes.

## Likely judge questions

**Does this diagnose stenosis?** No. The engineered narrowings are controlled research geometries; Case 03 is not a confirmed stenosis diagnosis. The prototype has no demonstrated diagnostic accuracy or clinical utility.

**Are these measured patient flows?** No. Flow rates and boundary conditions are prescribed. Patient-specific physiological boundary conditions have not been established.

**How do you know the calculations are correct?** The straight-pipe case was compared with the Hagen–Poiseuille solution: analytical drop 0.217200 Pa; coarse, medium and fine errors 1.99%, 0.96% and 0.53%. Conservation, residual and mesh checks provide additional numerical verification. These checks do not physically validate complex airway predictions.

**Is the mesh-independent result?** No. Static drop changes across the three Case 03 meshes, and total loss changes non-monotonically. The grids do not justify a formal GCI claim.

**Why does shape matter?** Similar minimum areas do not encode where narrowing sits, its orientation, the downstream branches, or the resulting pressure and momentum distribution. This single controlled pair suggests sensitivity; it does not establish a population rule.

**What is missing?** Independent flow/pressure measurements in matched geometries, justified patient-specific boundary conditions, transient breathing, improved near-wall resolution, and broader case sampling. Wall shear is a first-cell gradient proxy on an unlayered tetrahedral mesh.

## Project identity for GitHub

**About description:** An interactive computational airway research platform exploring how CT-derived geometry influences airflow through CFD simulations.

**Short bio:** Beyond airway anatomy. Into airflow. A reproducible CT-to-CFD research prototype.

**Overview:** RespiraFlow reconstructs airway geometry from CT-derived segmentations, runs prescribed OpenFOAM airflow simulations, and presents computed pressure, velocity, and flow-distribution evidence with explicit numerical checks and limitations.

**Suggested topics:** `computational-fluid-dynamics`, `openfoam`, `airway`, `medical-imaging`, `scientific-visualization`, `research-prototype`, `threejs`, `react`, `vite`.
