# RespiraFlow Phase 4–5 handoff

**9 December 2026.** Phase 4 completed its controlled numerical study. The eccentric comparison remains unresolved. Phase 5 completed the AeroPath Case 01 CT-to-surface demonstration and accepted a topology-checked STL for further CFD surface preparation.

## Phase 4 numerical reliability

- All nine controlled synthetic cases passed mesh, convergence, mass, wall-flux and area checks. Normal pressure-drop error against Hagen–Poiseuille fell from 2.165% on the coarse grid to 0.434% on the fine grid. Stenotic pressure drop increased by 9.110% from coarse to medium and 1.299% from medium to fine. The reported velocity metrics met the 2% engineering screen at both refinement steps.
- At matched flow on the medium stenotic mesh, the quartic inlet increased pressure drop and resistance by 8.491% and reduced peak speed by 6.778%. A 1% decrease or increase in throat radius changed pressure drop by +7.774% or −7.237%, respectively. These are controlled sensitivities. Their interaction with mesh resolution remains unresolved. [Phase 4 report](reports/phase4/report.md)
- The eccentric mesh passed `checkMesh` with 77,000 cells and 44.09° maximum non-orthogonality near the expansion. Four Phase 3 attempts and both Phase 4 diagnostics failed the steady convergence criterion. A second pressure correction reduced the matched-window median local continuity indicator by 85.3%, yet the maximum final residual was 0.06158 against 10⁻⁷. Reduced momentum relaxation produced a sustained oscillatory stall and a final pressure residual of 0.033192. The two diagnostics passed terminal conservation checks. The solver failure leaves pressure drop, resistance and velocity unsuitable for quantitative eccentric comparison. Physical unsteadiness remains unresolved. [Main diagnostic](reports/phase4/report.md#d--eccentric-solver-investigation) · [Relaxation diagnostic](reports/phase4/eccentric_relaxation_diagnostic.md)

### Scientific review evidence

The repository contains the Phase 4 scientific review package. A separately attributable Astra response was not found in the workspace evidence. The package supports these review points: wall faceting and inlet normalisation can affect apparent grid convergence, the stenotic pressure triplet does not establish an asymptotic order, fixed-plane profile norms merit comparison with cell-centred peak speed, and iteration histories alone do not establish physical instability. The controlled synthetic study establishes numerical behaviour and model sensitivity. Physical validation requires independent measurements. [Scientific review package](reports/phase4/scientific_review_package.md)

## Phase 5 AeroPath Case 01

AeroPath is a contrast-enhanced chest CT airway segmentation benchmark released under CC BY 4.0. The local demonstration used Case 01 and its supplied airway and lung labels. The CT and airway grids match exactly at 512 × 512 × 767 voxels and 0.684 × 0.684 × 0.500 mm spacing. Increasing I, J and K point left, posterior and superior. The LPS voxel origin is (−173.658, −334.658, −428.500) mm. [Dataset and licence](https://zenodo.org/records/10069289) · [Phase 5 report](reports/phase5/report.md)

The saved Slicer segmentation exactly matches the supplied 451,530-voxel airway annotation. Closed-surface conversion used Discrete Flying Edges, smoothing 0.5, decimation 0, oversampling 1 and computed normals. The original Slicer STL was exported in LPS at the CT millimetre scale. Repair removed duplicate, degenerate and local overlapping facets, then added four triangles using existing coordinates. The original CT, labels and STL were preserved. Three orthogonal vertex projections show the same gross airway shape before and after repair.

| STL audit | Original | Accepted derivative |
| --- | ---: | ---: |
| Triangles | 311,204 | 311,152 |
| Unique vertices | 155,574 | 155,560 |
| Connected components | 1 | 1 |
| Boundary edges | 0 | 0 |
| Non-manifold edges | 25 | 0 |
| Excess duplicate triangles | 10 | 0 |
| Zero-area triangles | 12 | 0 |
| LPS extents (mm) | 183.077 × 126.879 × 247.296 | Identical |

### Files and reproduction

| Location | Contents and dependencies |
| --- | --- |
| `reports/phase4/`, `configs/phase4.json`, `respiraflow/phase4*.py` | Phase 4 reports, protocol settings and drivers. The recorded study used Python and FoamWin OpenFOAM Foundation 14 build `14-cf21a6baebd5`. |
| `results/phase4-run-01/` and `results/phase{3,4}-eccentric-evidence.zip` | Local native cases and retained eccentric evidence. See the [restore and read-only review instructions](docs/phase4_eccentric_evidence.md). |
| `local_data/phase5_demo/aeropath_case_01/` | Original CT, two NIfTI labels, saved `.seg.nrrd`, original STL and accepted `AeroPath_Airway_Case01_repaired.stl`. |
| `reports/phase5/` | Slicer reconstruction steps, original audit and repair evidence. Audit dependencies are Python with NumPy 2.2.6, and Matplotlib 3.10.3 for visual projections. |

For Phase 4, review the saved comparison and verification records first. The existing [Phase 4 report](reports/phase4/report.md) documents reproduction commands and distinguishes offline evidence extraction from a diagnostic solve. For Phase 5, load the local CT and saved segmentation in Slicer, recreate the closed-surface representation with the recorded parameters and export a separate LPS STL at scale 1.0. Compare CT and label grids and audit the STL using exact-coordinate edge incidence, component counts and duplicate and area checks. Use the saved accepted derivative and its SHA-256 as the comparison reference. Byte-identical AeroPath export and versioned repair replay are unverified. [Original audit](reports/phase5/aeropath_case01_geometry_audit.md) · [Repair audit and hashes](reports/phase5/aeropath_case01_geometry_repair.md)

## Limitations and Phase 6 prerequisites

1. Complete the detailed CT-to-surface overlay and retained-branch review. The current visual comparison covers gross shape. Global self-intersection has not been checked.
2. Prepare a separate CFD surface. Record truncation planes and named inlet, outlet and wall patches, verify the millimetre-to-metre conversion, then audit surface and volume mesh quality before a solver run. Define the boundary conditions and numerical acceptance checks in advance.
3. For patient-specific research, establish authorised data access, institutional review and consent or waiver as applicable, approved de-identification and storage, and qualified clinical and biomedical collaboration. Define case selection, adequate scan coverage, segmentation uncertainty and independent validation measurements in the research protocol. Keep eccentric aerodynamic comparisons open until acceptable solver evidence is available. [Phase 6 roadmap](<RespiraFlow_PHASE_PLAN (2).md>)

## Git state at handoff

| Commit | Scope |
| --- | --- |
| `603305694ccd82462f46256d7641c4a0778972eb` | Phase 4 numerical reliability. Both local `main` and the local `origin/main` tracking ref point here. |
| `b9c6be13c19c659806662df8129a8b969cceb475` | Phase 2–3 completion checkpoint. |
| `402b17ae35f763551429e277d0e039638c50825a` | Phase 2 normal and stenotic CFD baseline. |
| `313a7c336b6d7f70b1746502a90733a9e402af46` | Phase 1 straight-pipe benchmark. |

The handoff stages the `.gitignore` change, the three Phase 5 reports and this checkpoint. The root `/local_data/` rule excludes the original and repaired data, and `git ls-files -- local_data/` returned no tracked paths. No handoff commit or push was made.
