# Eccentric stenosis · Momentum-relaxation diagnostic

## Controlled comparison

One native OpenFOAM Foundation 14 steady laminar `foamRun` used a fresh copy of the 77,000-cell Phase 3 eccentric attempt 1. The original dictionary confirmed the settings listed in the Phase 4 report. The only solution-setting change was momentum equation relaxation from 0.8 to 0.4. Both cases used the same starting fields, SIMPLEC, a momentum predictor, one non-orthogonal correction, pressure relaxation 0.9, bounded linear-upwind momentum convection, and a 2,000-iteration cap with a 10⁻⁷ residual target. The earlier Phase 4 run used two pressure corrections and was excluded from the controlled comparison. [Phase 4 attempt settings](report.md#d--eccentric-solver-investigation)

SHA-256 hashes cover every file in `0/`, `constant/` and `system/` in both cases. The mesh, physical properties, boundary and initial fields, and spatial schemes matched byte for byte. In addition to the single numeric substitution in `fvSolution`, two output settings in `controlDict` changed. Writing native binary fields at every outer iteration allowed all requested quantities to be sampled on the same iterations without changing the solved equations or restarting from disk. [Input hashes](../../results/eccentric-relaxation-04/input-hashes.json) · [Diagnostic solver dictionary](../../results/eccentric-relaxation-04/system/fvSolution)

## Measurements

The pressure difference is upstream minus downstream area-weighted static pressure at 70 and 140 mm, using density 1.204 kg/m³. At both stations the adjacent straight prisms have equal axial lengths, so the adjoining cell pressures have equal interpolation weights. Peak speed is the largest internal cell velocity magnitude, with its cell ID and volume centroid recorded. Probe vectors were sampled in the cells nearest the selected expansion-side and downstream positions. Their actual centroids in millimetres were (−2.941, −3.753, 105.509) and (1.636, 0.000, 120.500). Outlet reversal counts faces with native outward flux below zero and sums their inward flux magnitudes. Residuals are the largest logged initial linear-solve residual per field in each outer iteration. [Extraction procedure](../../results/eccentric-relaxation-04/extract.py) · [Measurements](../../results/eccentric-relaxation-04/measurements.csv) · [Residuals](../../results/eccentric-relaxation-04/residuals.csv)

Across matched iterations 463–562, lowering momentum relaxation reduced the median normalized velocity residuals but raised the median normalized pressure residual. The source run stopped at iteration 562, so later diagnostic iterations have no matched attempt-1 observations.

| Momentum relaxation | p | Ux | Uy | Uz |
|---|---:|---:|---:|---:|
| 0.8, original attempt 1 | 0.03041 | 0.04560 | 0.06177 | 0.00868 |
| 0.4, diagnostic | 0.05950 | 0.03309 | 0.04315 | 0.00668 |

## Solver outcome and conservation

**Outcome B · Oscillatory stall with slow drift.** The solver reached the 2,000-iteration cap and wrote the terminal fields. The final initial residuals were 0.033192 for pressure, 0.024839 for Ux, 0.032299 for Uy and 0.002947 for Uz. Pressure had the largest residual, about 332,000 times the 10⁻⁷ target. The median pressure residual decreased from 0.04130 in iterations 1501–1600 to 0.03259 in 1701–1800, then rose to 0.03398 in 1901–2000. The late history shows a persistent oscillation and a stalled residual reduction near the cap. [Solver log](../../results/eccentric-relaxation-04/foamRun.log)

The terminal inlet and net outlet flows were 1.5707963268 × 10⁻⁴ and 1.5707953383 × 10⁻⁴ m³/s. Inlet–outlet imbalance was 6.29 × 10⁻⁵%, maximum internal plane-flow deviation was 1.49 × 10⁻⁴%, and target-flow error was zero to recorded precision. Wall flux was zero. These values satisfy the existing flux criteria. The residual criterion failed independently. [Terminal flux field](../../results/eccentric-relaxation-04/2000/phi)

## Late-iteration stability and outlet reversal

The saved measurement and residual histories each contain 2,000 aligned records. The final 500 iterations give the following ranges. Relative spans are peak to peak divided by the late-window mean.

| Quantity | Iterations 1501–2000 | Iteration 2000 |
|---|---:|---:|
| Static pressure difference, Pa | 0.512982–0.515480 (0.486% span) | 0.514328 |
| Peak cell speed, m/s | 1.348156–1.353049 (0.363% span) | 1.348265 |
| Axial location of peak speed, mm | 117.5–158.5 | 117.5 |
| Outlet faces with reversed flux, of 385 | 0–30 | 21 |
| Summed inward outlet flux, m³/s | 0–1.49 × 10⁻⁶ | 1.09 × 10⁻⁶ |

Pressure difference and peak speed stayed within narrow bands, though the location of the maximum moved. The terminal peak was in cell 14219 at (1.636, 0.000, 117.500) mm. Reverse flux occurred in 403 of the last 500 iterations, reaching 0.950% of prescribed inlet flow in that window and 0.696% at the final iteration. Its summed magnitude captures intermittent local inflow that is largely hidden by the net outlet balance.

To compare oscillations, a quadratic trend was removed from each window before applying a Hann window and examining Fourier peaks at periods of 10–100 iterations. The pressure residual had a dominant component near 64 iterations over iterations 1001–1500, then near 29 iterations over 1751–2000. In that final window the pressure difference, peak speed and reverse outlet flux also had dominant components near 28–30 iterations. The Uy residual had a longer component near 57 iterations. These are approximate periods in solver iterations. The shared components establish concurrent variation in those signals. The direction of causality and physical flow stability remain unresolved. [Measurement history](../../results/eccentric-relaxation-04/measurements.csv) · [Residual history](../../results/eccentric-relaxation-04/residuals.csv)

## Conclusion

Reducing momentum relaxation to 0.4 improved the matched-window velocity residuals, worsened the matched-window pressure residual and left a sustained coupled oscillation at the iteration cap. Small late-window spans in pressure difference and peak speed coexisted with intermittent outlet reversal and failed residual convergence. The terminal pressure and velocity are therefore diagnostic values from a stalled steady run. The eccentric case remains unresolved for quantitative aerodynamic comparison.
