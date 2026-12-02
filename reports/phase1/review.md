# Phase 1 scientific review package

**2 December 2026 · Numerical verification passed.** Three native OpenFOAM runs on Windows produced pressure, velocity and face flux fields for the straight-pipe benchmark. The full local run is in `results/phase1-run-03`, with the technical report, plots, numerical data and original case logs. [Run instructions](../../README.md) · [Protocol](../../docs/phase1_protocol.md) · [Configuration](../../configs/phase1.json)

## Model and measurement

- Rigid circular pipe, 0.020 m diameter and 0.50 m length. Constant air density 1.204 kg/m³ and dynamic viscosity 1.81 × 10⁻⁵ Pa·s represent the prescribed 20 °C benchmark inputs.
- Steady incompressible Newtonian flow satisfies ∇·u = 0 and ρ(u·∇)u = −∇p + μ∇²u. Mean inlet speed is 0.50 m/s. A face-averaged parabola imposes the nominal volumetric flow. The wall is stationary and no-slip. Outlet velocity uses zero normal gradient and outlet static gauge pressure is 0 Pa.
- Area-weighted static pressure is sampled at z = 0.10 and 0.40 m. The solver writes kinematic pressure, which is multiplied by density to convert to Pa. Centred interpolation from the two adjoining cells gives the plane pressure and centreline velocity. Mean axial velocity at z = 0.25 m is the native axial flux divided by the mesh area.
- The independent circular-pipe solution gives Re = 665.19, Q = 1.57079633 × 10⁻⁴ m³/s, mean speed 0.50 m/s, centreline speed 1.00 m/s and pressure gradient magnitude 0.724 Pa/m. Hagen–Poiseuille gives Δp = 8μQΔz/(πR⁴) = 0.217200 Pa over 0.30 m.

## Discretisation and evidence

The five-block hexahedral O-grid uses circular arcs and axial extrusion. Core, radial and axial counts are 7/4/40, 11/6/60 and 17/9/80. All meshes passed full geometry and topology checks and their inlet sections and walls were visually inspected. Maximum non-orthogonality was 21.79°, 28.60° and 33.66°. Maximum aspect ratios were 20.08, 22.74 and 28.01.

OpenFOAM Foundation 14 build `14-cf21a6baebd5` ran the steady `incompressibleFluid` module on the portable FoamWin win.9 native port. The finite-volume case uses SIMPLEC, bounded linear-upwind momentum convection, Gauss linear gradients, corrected diffusion and one non-orthogonal correction. Pressure uses conjugate gradients with DIC preconditioning. Velocity uses symmetric Gauss–Seidel smoothing. Linear tolerances are 10⁻¹¹ absolute and 0.01 relative, with final-solver settings using zero relative tolerance. Pressure and momentum relaxation factors are 0.9 and 0.8.

| Mesh | Cells | Δp (Pa) | Mean velocity (m/s) | Centreline and sampled peak (m/s) | Mass imbalance | Iterations |
|---|---:|---:|---:|---:|---:|---:|
| Coarse | 6,440 | 0.22152511 | 0.50422104 | 1.00029976 | 4.37 × 10⁻¹⁰% | 108 |
| Medium | 23,100 | 0.21927693 | 0.50170336 | 0.99988466 | 6.33 × 10⁻¹⁰% | 100 |
| Fine | 72,080 | 0.21835147 | 0.50071219 | 0.99986114 | 4.93 × 10⁻¹⁰% | 134 |

Inlet and outlet mass flow both round to 1.89123878 × 10⁻⁴ kg/s on all three meshes. The largest final-iteration initial residual is 9.67 × 10⁻⁸ across all measured fields and meshes. All nine automated tests passed, including a separate OpenFOAM solve of the coarse case.

| Mesh refinement | Δp change | Mean velocity change | Centreline change |
|---|---:|---:|---:|
| Coarse to medium | 1.0253% | 0.50183% | 0.041515% |
| Medium to fine | 0.42384% | 0.19795% | 0.0023518% |

Successive changes use the finer mesh as the reference. Fine-mesh errors against the analytical solution are 0.53014% for pressure drop, 0.14244% for mean speed and 0.013886% for centreline speed. The medium-to-fine pressure and centreline changes meet the 2% targets, mass imbalance meets the 0.5% target on every mesh, and fine pressure error meets the 5% target.

## Run history and limitations

The first coarse run converged, then post-processing failed because the build appends `s` to the iteration labels. The parser was corrected and tested against that format. The next run used GAMG for pressure. Its coarse and medium cases converged, and the medium case took 70.2 seconds. The DIC-preconditioned conjugate-gradient run of the same medium case took 12.2 seconds and agreed in pressure drop within 10⁻¹² Pa in this comparison. The slower GAMG fine run was stopped after the final method converged. The accepted run uses the same pressure solver across all meshes with the original discretisation, physics and acceptance limits.

The faceted wall slightly reduces cross-sectional area. Combined with the fixed inlet flow, this explains the small positive bias in mean velocity. Pressure and mean velocity move toward their analytical values with refinement. The centreline estimate changes much less between medium and fine, with a slightly larger absolute analytical error on the fine mesh. The grids establish sensitivity for this case. An observed convergence order or independent physical validation would require further evidence.
